import argparse
import json
import os
import re
import time
from multiprocessing import Lock, Value

import requests
from openai import OpenAI


class SharedRateLimiter:
    def __init__(self, calls_per_second):
        self.interval = 1.0 / calls_per_second
        self.last_call = Value("d", 0.0)
        self.lock = Lock()

    def __call__(self, func):
        def wrapper(*args, **kwargs):
            with self.lock:
                current_time = time.time()
                time_passed = current_time - self.last_call.value
                if time_passed < self.interval:
                    time.sleep(self.interval - time_passed)
                self.last_call.value = time.time()
            return func(*args, **kwargs)

        return wrapper


class CHAT:
    def __init__(self, file="key.json"):
        self.key = os.getenv("OPENAI_API_KEY")
        self.base = "https://burn.hair/v1"
        self._rate_limiter = SharedRateLimiter(calls_per_second=8)
        return

    @property
    def generate(self):
        return self._rate_limiter(self._generate)

    def _generate(
        self,
        message,
        model_name="gpt-4o-2024-08-06",
        temperature=0.8,
        max_new_tokens=8192,
    ):
        while 1:
            try:
                client = OpenAI(api_key=self.key, base_url=self.base)
                response = client.chat.completions.create(
                    temperature=temperature,
                    max_tokens=max_new_tokens,
                    top_p=1,
                    frequency_penalty=0,
                    presence_penalty=0,
                    model=model_name,
                    messages=message,
                    seed=42,
                )
                outputs = response.choices[0].message.content
                break
            except Exception as err:
                print(f"OpenAI API 异常: {err}")

        return outputs

    def check_condition(self, conditon):
        chat_message_list = []
        system_prompt = """以下条件表达式来自于由PHP编写的WordPress插件源码，请判断该条件表达式是否与身份及权限验证有关。
如果有关请输出Yes，无关请输出No, 并用自然语言描述该条件表达式。
请以json形式输出结果如下：
{
    summary: "...",
    result: "Yes/No"
}
"""
        chat_message_list.append({"role": "user", "content": system_prompt})
        chat_message_list.append(
            {"role": "assistant", "content": "好的，请输入表达式"}
        )
        prompt1 = "(empty($_SERVER['HTTPS']) ||(isset($_SERVER['HTTPS']) && $_SERVER['HTTPS'] == 'off'))"
        answer1 = """{
    "summary": "该条件表达式用于检查当前请求是否使用 HTTPS 协议，而不是直接用于身份或权限验证。",
    "result": "No"
}
"""
        chat_message_list.append({"role": "user", "content": prompt1})
        chat_message_list.append({"role": "assistant", "content": answer1})
        prompt1 = "NOT (!wp_verify_nonce($json_api->query->nonce, $nonce_id)) AND (!validate_username($username) || in_array($username, $invalid_usernames))"
        answer1 = """{
    "summary": "该条件表达式用于验证请求的合法性和用户名的有效性，涉及身份和权限验证。",
    "result": "Yes"
}
"""
        chat_message_list.append({"role": "user", "content": conditon})
        out_response = {"summary": "error", "result": "Yes"}
        for _ in range(5):
            try:
                response = self.generate(chat_message_list)
                out_response = json.loads(response)
                break
            except:
                summary_pattern = r'"summary":\s*"([^"]+)"'
                result_pattern = r'"result":\s*"([^"]+)"'

                # 使用 re.search() 提取匹配内容
                summary_match = re.search(summary_pattern, response)
                result_match = re.search(result_pattern, response)

                # 获取匹配结果并输出
                if summary_match:
                    summary_value = summary_match.group(1)
                    # print("Summary:", summary_value)

                if result_match:
                    result_value = result_match.group(1)
                    # print("Result:", result_value)
                if result_match and summary_match:
                    out_response = {
                        "summary": summary_value,
                        "result": result_value,
                    }
                    break
                print("condition 解析错误")

        return out_response


Baidu_api_key = "GQwjpe694vfn5M0Lue9YD01K"
Baidu_secret_key = "y1DLijl8vAuVXi01Io9lDSCwVtC40Q03"


def get_access_token():
    """
    使用 API Key，Secret Key 获取access_token，替换下列示例中的应用API Key、应用Secret Key
    """

    url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={Baidu_api_key}&client_secret={Baidu_secret_key}"

    payload = json.dumps("")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}

    response = requests.request("POST", url, headers=headers, data=payload)
    return response.json().get("access_token")


def generate_baidu(message, model, args, depth=0):
    while 1:
        try:
            url = (
                "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/llama_3_8b?access_token="
                + get_access_token()
            )

            payload = json.dumps(
                {
                    "messages": message,
                    "temperature": args.temperature,
                }
            )
            headers = {"Content-Type": "application/json"}

            response = requests.request(
                "POST", url, headers=headers, data=payload
            )
            output = json.loads(response.text).get("result")
            break
        except Exception as err:
            print(f"API 异常: {err}")
    return output


def generate(message, model, args, depth=0):
    while 1:
        try:
            client = OpenAI(api_key=API_KEY, base_url=API_BASE)
            response = client.chat.completions.create(
                temperature=args.temperature,
                max_tokens=args.max_new_tokens,
                top_p=1,
                frequency_penalty=0,
                presence_penalty=0,
                model=args.model_name,
                messages=message,
                seed=42,
            )
            outputs = response.choices[0].message.content
            break
        except Exception as err:
            print(f"OpenAI API 异常: {err}")

    return outputs


def main(args):
    # fastchat_test()
    system_prompt = (
        input("system:") or "现在你是我的私人助手,请用中文回答我的问题。"
    )
    chat_message_list = [
        # {"role": "system",
        #  "content": "You are the code security risks analyser, and you need to analyse the code given by the user and respond to questions in a user-specified format."}
        # {
        #     "role": "user",
        #     "content": system_prompt
        # },
        # {
        #     "role": "assistant",
        #     "content": "OK, I will do that now"
        # }
    ]  # 当前对话中上下文内容，根据不同需求进行自由调整

    while True:
        try:
            # Create an instance of the OpenAI class\
            prompt = input("user:")
            if prompt == "CLEAR":
                system_prompt = (
                    input("system:")
                    or "现在你是我的私人助手,请用中文回答我的问题。"
                )
                chat_message_list = [
                    # {
                    #     "role": "user",
                    #     "content": system_prompt
                    # },
                    # {
                    #     "role": "assistant",
                    #     "content": "OK, I will do that now"
                    # }
                ]
                continue
            if prompt == "EXIT":
                break
            if prompt == "":
                continue
            if prompt == "\n":
                continue
            chat_message_list.append({"role": "user", "content": prompt})
            response = generate(chat_message_list, args.func, args)
            chat_message_list.append({"role": "assistant", "content": response})
            print("assistant:", response)
        except:
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--project", type=str, default="openharmony/communication_dsoftbus"
    )
    parser.add_argument(
        "--func",
        type=str,
        default="static void OnP2pVerifyMsgReceived(int32_t channelId, const char *data, uint)",
    )
    parser.add_argument("--out_file", type=str, default="out.json")
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--repetition_penalty", type=float, default=1.5)
    parser.add_argument("--max-new-tokens", type=int, default=1000)
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--message", type=str, default="Hello! Who are you?")
    parser.add_argument("--n_sample", type=int, default=1)
    parser.add_argument(
        "--vul_code_database",
        type=str,
        default="func_sample_database_test_1k.jsonl",
    )
    parser.add_argument("--model_name", type=str, default="gpt-3.5-turbo")
    args = parser.parse_args()

    # # Reset default repetition penalty for T5 models.
    # if "t5" in args.model_path and args.repetition_penalty == 1.0:
    #     args.repetition_penalty = 1.2

    main(args)
