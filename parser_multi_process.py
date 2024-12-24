import argparse
import concurrent.futures
import json
import logging
from dataclasses import dataclass
from pathlib import Path

import tree_sitter_php as tsphp
from tqdm import tqdm
from tree_sitter import Language, Node

from chat_multi_process import CHAT
from getGraph.CFG import CFG

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class ActionTuple:
    """Represents a condition-action pair found in the code."""

    condition: str
    action: str
    file_path: str = ""
    condition_summary: str = ""
    action_summary: str = ""
    func_path: str = ""


class ConditionExtractor:
    """Handles the extraction and analysis of conditions from PHP code."""

    def __init__(self, chat_bot: CHAT):
        self.chat_bot = chat_bot

    def get_all_conditions(
        self, node: Node, current_condition: str = ""
    ) -> str:
        """Recursively extracts all conditions from a node.

        Args:
            node: The current tree-sitter node
            current_condition: Accumulated condition string

        Returns:
            Complete condition string
        """
        if node.type in ["function_definition", "method_declaration"]:
            return current_condition

        if node.type in ["else_if_clause", "else_clause"]:
            return self._handle_else_conditions(node, current_condition)

        if node.type == "if_statement":
            return self._handle_if_condition(node, current_condition)

        return (
            self.get_all_conditions(node.parent, current_condition)
            if node.parent
            else current_condition
        )

    def _handle_else_conditions(
        self, node: Node, current_condition: str
    ) -> str:
        """Handle conditions in else/elif clauses."""
        conditions = []
        parent_condition = node.parent.child_by_field_name("condition")

        if parent_condition:
            conditions.append(
                f"NOT {self._clean_condition_text(parent_condition)}"
            )

        # Add previous else-if conditions
        for child in node.parent.children:
            if child == node:
                break
            if child.type == "else_if_clause":
                child_condition = child.child_by_field_name("condition")
                if child_condition:
                    conditions.append(
                        f"NOT {self._clean_condition_text(child_condition)}"
                    )

        # Add current else-if condition if applicable
        if node.type == "else_if_clause":
            node_condition = node.child_by_field_name("condition")
            if node_condition:
                conditions.append(self._clean_condition_text(node_condition))

        new_condition = " AND ".join(conditions)
        combined = (
            f"{new_condition} AND {current_condition}"
            if current_condition
            else new_condition
        )

        return self.get_all_conditions(node.parent.parent, combined)

    def _handle_if_condition(self, node: Node, current_condition: str) -> str:
        """Handle conditions in if statements."""
        condition_node = node.child_by_field_name("condition")
        if not condition_node:
            return current_condition

        new_condition = self._clean_condition_text(condition_node)
        combined = (
            f"{new_condition} AND {current_condition}"
            if current_condition
            else new_condition
        )

        return self.get_all_conditions(node.parent, combined)

    @staticmethod
    def _clean_condition_text(node: Node) -> str:
        """Clean and format condition text."""
        return node.text.decode().replace("\n", "").replace("\t", "")


class PHPAnalyzer:
    """Handles the analysis of PHP files and projects."""

    def __init__(self, debug: bool = False, max_workers: int = 8):
        self.debug = debug
        self.max_workers = max_workers

    def analyze_project(self, project_path: str) -> list[ActionTuple]:
        """Analyze an entire PHP project.

        Args:
            project_path: Path to the project directory

        Returns:
            List of extracted ActionTuples
        """
        project_dir = Path(project_path)
        out_dir = Path(f"{project_path}_out")
        out_dir.mkdir(exist_ok=True)

        php_files = list(project_dir.rglob("*.php"))
        process_args = [
            (
                str(f),
                str(
                    out_dir
                    / f"{f.relative_to(project_dir).as_posix().replace('/', '_')}.json"
                ),
            )
            for f in php_files
        ]

        total_tuples = []
        total_orig_num = 0

        with concurrent.futures.ProcessPoolExecutor(
            max_workers=self.max_workers
        ) as executor:
            future_to_file = {
                executor.submit(self._process_single_file, args): args[1]
                for args in process_args
            }

            with tqdm(
                total=len(future_to_file), desc="Processing files"
            ) as pbar:
                for future in concurrent.futures.as_completed(future_to_file):
                    try:
                        tuples, orig_num = future.result()
                        total_tuples.extend(tuples)
                        total_orig_num += orig_num
                    except Exception as e:
                        logger.error(
                            f"Error processing {future_to_file[future]}: {str(e)}"
                        )
                    finally:
                        pbar.update(1)

        logger.info(
            f"Analysis complete: {len(process_args)} files, {total_orig_num} original operations, {len(total_tuples)} sensitive operations"
        )
        return total_tuples

    def _process_single_file(
        self, args: tuple
    ) -> tuple[list[ActionTuple], int]:
        """Process a single PHP file."""
        filepath, out_path = args

        chat_bot = CHAT()
        condition_extractor = ConditionExtractor(chat_bot)
        PHP_LANGUAGE = Language(tsphp.language_php())
        cfg_tree = CFG(PHP_LANGUAGE, self.debug)

        if Path(out_path).exists():
            return [], 0

        try:
            with open(filepath, encoding="utf-8") as f:
                code = f.read()

            orig_actions = cfg_tree.get_orig_tuple(code)
            if not orig_actions:
                return [], 0

            logger.info(
                f"Extracted {len(orig_actions)} sensitive targets from {filepath}"
            )
            action_tuples = self._analyze_tuples(
                orig_actions, filepath, condition_extractor
            )

            if action_tuples:
                self._save_results(action_tuples, out_path)

            return action_tuples, len(orig_actions)

        except Exception as e:
            logger.error(f"Error processing {filepath}: {str(e)}")
            return [], 0

    def _analyze_tuples(
        self,
        nodes: list[Node],
        file_path: str,
        condition_extractor: ConditionExtractor,
    ) -> list[ActionTuple]:
        """Analyze nodes to extract action tuples."""
        action_tuples = []

        for node in nodes:
            if node.type in ["if_statement", "else_if_clause", "else_clause"]:
                body = node.child_by_field_name("body")
                if body:
                    condition = condition_extractor.get_all_conditions(node)
                    action = body.text.decode()
                    action_tuple = ActionTuple(
                        condition=condition, action=action, file_path=file_path
                    )

                    # Verify condition with chat bot
                    result = condition_extractor.chat_bot.check_condition(
                        condition
                    )
                    if result["result"].upper() == "YES":
                        action_tuple.condition_summary = result["summary"]
                        action_tuples.append(action_tuple)

        return action_tuples

    @staticmethod
    def _save_results(action_tuples: list[ActionTuple], output_path: str):
        """Save analysis results to JSON file."""
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(
                action_tuples,
                f,
                ensure_ascii=False,
                indent=4,
                default=lambda obj: obj.__dict__,
            )


def main():
    """Main entry point for the PHP analyzer."""
    parser = argparse.ArgumentParser(description="PHP code analysis tool")
    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        default=False,
        help="Enable debug mode",
    )
    parser.add_argument(
        "-p",
        "--project_path",
        default="samples/masterstudy-lms-learning-management-system_3106587",
        help="Path to the PHP project to analyze",
    )
    parser.add_argument(
        "-m",
        "--max_workers",
        type=int,
        default=8,
        help="Maximum number of workers",
    )

    args = parser.parse_args()

    analyzer = PHPAnalyzer(args.debug, args.max_workers)
    analyzer.analyze_project(args.project_path)


if __name__ == "__main__":
    main()
