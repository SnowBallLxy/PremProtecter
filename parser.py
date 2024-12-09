'''
@ Author: cxxz
@ Date: 2024-12-09 16:50:48
@ Description: cxxz's file
'''
from xml.sax import parse
import argparse
import tree_sitter_php as tsphp
from tree_sitter import Language, Parser
from getGraph.AST import AST
from getGraph.CFG import CFG
PHP_LANGUAGE = Language(tsphp.language_php()) 

def get_condition(root) -> "condition string" :




if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--debug",
                        default=False,
                        action="store_true",
                        help="debug mode." )
    args = parser.parse_args()

    cfg_tree = CFG(PHP_LANGUAGE, args.debug)
    # code = open("json-api-user_2993112/controllers/User.php",'r').read()
    code = open("/home/wxc/iie-work/logic_vd/php_projects/spip-v4.3.5/ecrire/action/calculer_taille_cache.php",'r').read()
    cfg_tree.see_cfg(code)