import json
import os
import re
import time
from multiprocessing import Lock, Value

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
    def __init__(self):
        self.key = os.getenv("OPENAI_API_KEY")
        self.base = os.getenv("OPENAI_BASE_URL")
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
