import os
import openai
import backoff
import time
import requests
import json
import queue
import threading
from typing import Optional
from openai import OpenAI
from openai._exceptions import RateLimitError, APIError, APIConnectionError
from .LLM_utils import (
    AccessTerminatedException,
    OutOfQuotaException,
    aggregate_usage_summaries,
    extract_usage_summary,
    model2max_context,
    num_tokens_from_string,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, 'model.json'), 'r', encoding='utf-8') as f:
    config = json.load(f)
    support_models = config["support_models"]

ALIBABA_MAX_OUTPUT_TOKENS = 8192

class Api_Agent:
    def __init__(
        self,
        model_name: str,
        name: str,
        api_key: str,
        temperature: float,
        token_number: Optional[int] = None,
        sleep_time: float = 0,
        backend: str = "siliconflow",
        base_url: Optional[str] = None,
    ) -> None:
        """Create an agent

        Args:
            model_name(str): model name
            name (str): name of this agent
            temperature (float): higher values make the output more random, while lower values make it more focused and deterministic
            sleep_time (float): sleep because of rate limits
        """
        self.model_name = model_name
        self.name = name
        self.api_key=api_key
        self.temperature = temperature
        self.token_number = token_number
        self.memory_lst = []
        self.sleep_time = sleep_time
        self.backend = backend
        self.base_url = (base_url or "").strip() or None
        self.usage_history = []

    @staticmethod
    def _build_alibaba_model_candidates(model_name: str) -> "list[str]":
        """为阿里 DashScope 构建可能可用的模型名候选。"""
        mapping = {
            "Qwen/Qwen2.5-32B-Instruct": "qwen2.5-32b-instruct",
            "Qwen/Qwen2.5-72B-Instruct": "qwen2.5-72b-instruct",
        }
        candidates = [model_name]

        mapped = mapping.get(model_name)
        if mapped:
            candidates.append(mapped)

        if "/" in model_name:
            stripped = model_name.split("/", 1)[1]
            candidates.append(stripped)
            candidates.append(stripped.lower())

        seen = set()
        ordered = []
        for c in candidates:
            if c and c not in seen:
                seen.add(c)
                ordered.append(c)
        return ordered

    @backoff.on_exception(backoff.expo, (RateLimitError, APIError, APIConnectionError), max_tries=20)
    def query(self, messages: "list[dict]", max_tokens: int, temperature: float) -> str:
        """make a query

        Args:
            messages (list[dict]): chat history in turbo format
            max_tokens (int): max token in api call
            api_key (str): openai api key
            temperature (float): sampling temperature

        Raises:
            OutOfQuotaException: the apikey has out of quota
            AccessTerminatedException: the apikey has been ban

        Returns:
            str: the return msg
        """
        time.sleep(self.sleep_time)
        if self.backend != "custom":
            assert self.model_name in support_models, f"Not support {self.model_name}. Choices: {support_models}"


        if self.backend == "openai":
            url = self.base_url or "https://sg.uiuiapi.com/v1"
            try:
                client = OpenAI(
                    api_key=self.api_key,
                    base_url=url,
                )
                response = client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                self._record_usage(response)
                return response.choices[0].message.content

            except RateLimitError as e:
                if "You exceeded your current quota, please check your plan and billing details" in e.user_message:
                    raise OutOfQuotaException(self.api_key)
                elif "Your access was terminated due to violation of our policies" in e.user_message:
                    raise AccessTerminatedException(self.api_key)
                else:
                    raise e
        

        elif self.backend == "siliconflow":
            base_url = self.base_url or "https://api.siliconflow.cn/v1"
            client= OpenAI(
                api_key=self.api_key,
                base_url=base_url,
            )

            for attempt in range(3):
                try:
                    response = client.chat.completions.create(
                        messages=messages,
                        model=self.model_name,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                    self._record_usage(response)
                    return response.choices[0].message.content
                except Exception as e:
                    print(f"Attempt {attempt + 1}: Exception occurred: {e}")
                
                if attempt < 2:
                    time.sleep(1)
                else:
                    raise Exception(f"SiliconFlow API failed after 3 attempts.")
                

        elif self.backend == "uiui":
            base_url = self.base_url or "https://sg.uiuiapi.com/v1"
            client= OpenAI(
                api_key=self.api_key,
                base_url=base_url,
            )

            for attempt in range(3):
                try:
                    response = client.chat.completions.create(
                        messages=messages,
                        model=self.model_name,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                    self._record_usage(response)
                    return response.choices[0].message.content
                except Exception as e:
                    print(f"Attempt {attempt + 1}: Exception occurred: {e}")
                
                if attempt < 2:
                    time.sleep(1)
                else:
                    raise Exception(f"UIUI API failed after 3 attempts.")

        elif self.backend == "alibaba":
            # 阿里云 DashScope OpenAI 兼容接口
            base_url = self.base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"
            client = OpenAI(
                api_key=self.api_key,
                base_url=base_url,
            )
            request_max_tokens = min(max_tokens, ALIBABA_MAX_OUTPUT_TOKENS)

            model_candidates = self._build_alibaba_model_candidates(self.model_name)
            last_error = None

            for model_candidate in model_candidates:
                for attempt in range(3):
                    try:
                        response = client.chat.completions.create(
                            messages=messages,
                            model=model_candidate,
                            temperature=temperature,
                            max_tokens=request_max_tokens,
                        )
                        self._record_usage(response)
                        return response.choices[0].message.content
                    except Exception as e:
                        last_error = e
                        print(
                            f"Attempt {attempt + 1}: model={model_candidate} Exception occurred: {e}"
                        )

                        err_text = str(e).lower()
                        if "model_not_found" in err_text or "does not exist or you do not have access" in err_text:
                            # 当前模型名不可用，直接切换到下一个候选
                            break

                    if attempt < 2:
                        time.sleep(1)

            raise Exception(
                f"Alibaba DashScope API failed for candidates={model_candidates}. "
                f"Last error: {last_error}"
            )

        elif self.backend == "custom":
            if not self.base_url:
                raise Exception("Custom backend requires API base_url.")
            client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
            for attempt in range(3):
                try:
                    response = client.chat.completions.create(
                        messages=messages,
                        model=self.model_name,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                    self._record_usage(response)
                    return response.choices[0].message.content
                except Exception as e:
                    print(f"Attempt {attempt + 1}: Exception occurred: {e}")
                if attempt < 2:
                    time.sleep(1)
            raise Exception("Custom backend API failed after 3 attempts.")

        else:
            raise Exception(f"Unsupported backend: {self.backend}")
                

    def set_meta_prompt(self, meta_prompt: str):
        """Set the meta_prompt

        Args:
            meta_prompt (str): the meta prompt
        """
        self.memory_lst.append({"role": "system", "content": f"{meta_prompt}"})

    def add_event(self, event: str):
        """Add an new event in the memory

        Args:
            event (str): string that describe the event.
        """
        self.memory_lst.append({"role": "user", "content": f"{event}"})

    def add_memory(self, memory: str):
        """Monologue in the memory

        Args:
            memory (str): string that generated by the model in the last round.
        """
        self.memory_lst.append({"role": "assistant", "content": f"{memory}"})
        print(f"----- {self.name} -----\n{memory}\n")

    def reset_usage(self):
        self.usage_history = []

    def _record_usage(self, response):
        self.usage_history.append(
            extract_usage_summary(
                response=response,
                model_name=self.model_name,
                backend=self.backend,
                agent_name=self.name,
            )
        )

    def get_usage_summary(self):
        summary = aggregate_usage_summaries(self.usage_history, label=self.name)
        summary.update({
            "agent_name": self.name,
            "model_name": self.model_name,
            "backend": self.backend,
        })
        return summary



    def ask(self, temperature: float = None, timeout: int = 1000, max_attempt: int = 3):
        """Query for answer with retry logic
        Args:
            temperature: Temperature for generation
            timeout: Timeout in seconds for each attempt
            max_retries: Maximum number of retry attempts
        """
        
        # 计算 max tokens
        if self.token_number is None:
            max_token = model2max_context[self.model_name]
        else:
            max_token = self.token_number
        num_context_token = sum(
            num_tokens_from_string(m["content"], self.model_name)
            for m in self.memory_lst
        )
        output_max_token = max_token - num_context_token
        if output_max_token <= 0:
            print(f"[WARNING] max_tokens is negative ({output_max_token}). "
                f"Context too long: {num_context_token} tokens. "
                f"Model limit: {model2max_context[self.model_name]}.")
            return ""
    
        # 重试逻辑
        last_error = None
        for attempt in range(1, max_attempt + 1):
            result_queue = queue.Queue()
            
            def task():
                try:
                    result = self.query(
                        self.memory_lst, 
                        output_max_token, 
                        temperature=temperature if temperature else self.temperature
                    )
                    result_queue.put(("success", result))
                except Exception as e:
                    result_queue.put(("error", e))
            
            thread = threading.Thread(target=task)
            thread.start()
            thread.join(timeout)
            if thread.is_alive():
                last_error = Exception(f"Ask attempt {attempt}: timeout exceeded {timeout} seconds")
                continue
            status, result = result_queue.get()
            if status == "error":
                last_error = result
                continue
            
            return result
        
        raise Exception(f"All ask {max_attempt} attempts failed. Last error: {last_error}")


