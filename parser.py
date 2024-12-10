'''
@ Author: cxxz
@ Date: 2024-12-09 16:50:48
@ Description: cxxz's file
'''
import json
import os
from sys import orig_argv
from xml.sax import parse
import argparse
import tree_sitter_php as tsphp
from executing.executing import node_linenos
from tree_sitter import Language, Parser
from getGraph.AST import AST
from getGraph.CFG import CFG
from chat import CHAT
from tqdm import tqdm

chat_bot = CHAT()

PHP_LANGUAGE = Language(tsphp.language_php())


def get_all_condition(node,string=''):
    if node.type in ['function_definition', 'method_declaration']:
        return string
    elif node.type in ['else_if_clause', 'else_clause']:
        new_condition = 'NOT '+node.parent.child_by_field_name('condition').text.decode().replace('\n','').replace('\t','')
        for child in node.parent.children:
            if child == node:
                break
            elif child.type == 'else_if_clause':
                new_condition += 'AND NOT '+child.parent.child_by_field_name('condition').text.decode().replace('\n','').replace('\t','')
        if node.type == 'else_if_clause':
            new_condition += ' AND ' + node.child_by_field_name('condition').text.decode().replace('\n',
                                                                                                              '').replace(
                '\t', '')
        string = new_condition+' AND '+ string if string!="" else new_condition
        string = get_all_condition(node.parent.parent,string)
    elif node.type == 'if_statement':
        new_condition = node.child_by_field_name('condition').text.decode().replace('\n','').replace('\t','')
        string = new_condition+' AND '+ string if string!="" else new_condition
        string = get_all_condition(node.parent, string)
    else:
        string = get_all_condition(node.parent, string)
    return string


class Action_Tuple:
    def __init__(self, condition,action,file_path=''):
        self.condition = condition
        self.action = action
        self.condition_summary=''
        self.action_summary=''
        self.file_path = file_path
        self.func_path = ''



def analysis_tuples(tuples:[], file_path='') -> "condition string, action_string" :
    action_tuples = []
    print("extract conditions")
    for node in tuples:
        if node.type in ['if_statement', 'else_if_clause', 'else_clause']:
            action = node.child_by_field_name('body').text.decode()
            condition = get_all_condition(node)
            action_tuple = Action_Tuple(condition,action,file_path)
            action_tuples.append(action_tuple)
    check_result = []
    print("analysis conditions")
    for item in tqdm(action_tuples):
        result = chat_bot.check_condition(item.condition)
        if result['result'].upper()=='YES':
            item.condition_summary = result['summary']
            check_result.append(item)
    return check_result

def analysis_project(tree,dirpath):
    path = dirpath
    filepaths = []
    out_dir = dirpath+'_out'
    orig_tuple_num=0
    action_tuples=[]
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
    for root, _, files in os.walk(path):
        for file in files:
            if file.split('.')[-1] in ['php']:
                filepath = os.path.abspath(os.path.join(root, file))
                relpath = os.path.relpath(filepath, path).replace('\\', '/')
                filepaths.append(relpath)
    for f in tqdm(filepaths):
        out_file = f.replace('/','_').replace('.php','.json')
        sub,orig_sub_len=analysis_file(tree, os.path.join(dirpath,f),os.path.join(out_dir,out_file))
        action_tuples+=sub
        orig_tuple_num+=orig_sub_len
    print("分析完成")
    print(f"共分析{len(filepaths)}个文件，原始操作{orig_tuple_num}个，提取敏感操作{len(action_tuples)}个")
    return
def analysis_file(tree,filepath,out='action_tuples.json'):
    if os.path.exists(out):
        return [],0
    code = open(filepath, 'r', encoding='utf-8').read()
    orig_actions = tree.get_orig_tuple(code)
    if len(orig_actions)==0:
        return [],len(orig_actions)
    print(f"提取到敏感目标{len(orig_actions)}条")
    action_tuples = analysis_tuples(orig_actions,filepath)
    if len(action_tuples)==0:
        return [],len(orig_actions)
    json.dump(action_tuples, open(out, 'w', encoding='utf-8'), ensure_ascii=False,indent=4,default=lambda obj: obj.__dict__)
    return action_tuples, len(orig_actions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--debug",
                        default=False,
                        action="store_true",
                        help="debug mode." )
    args = parser.parse_args()

    cfg_tree = CFG(PHP_LANGUAGE, args.debug)
    # code = open("json-api-user_2993112/controllers/User.php",'r').read()
    # _ = analysis_file(cfg_tree, "json-api-user_2993112/controllers/User.php")
    _ = analysis_project(cfg_tree,"masterstudy-lms-learning-management-system_3106587")

