from xml.sax import parse

import tree_sitter_php as tsphp
from tree_sitter import Language, Parser
from getGraph.AST import AST
from getGraph.CFG import CFG
PHP_LANGUAGE = Language(tsphp.language_php()) 

def get_condition(root) -> "condition string" :




if __name__ == "__main__":
    cfg_tree = CFG(PHP_LANGUAGE)
    code = open("json-api-user_2993112/controllers/User.php",'r').read()
    cfg_tree.see_cfg(code)