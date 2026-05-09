import json
import os
import threading
from .debate.interact import Debate
from .utils.api_agent import Api_Agent

class MoA():
    _reward_model_cache = {}
    _reward_model_lock = threading.Lock()

    def __init__(self,
                 api_key:str,
                 backend:str,
                 if_single_chain:bool,
                 aggregator_model_name:str,
                 all_patient_info:str,
                 aggregator_token_number:int,
                 patient_info_list:list[str],
                 presenter_model_list:list[str],
                 agent_type_list:list[str],
                 debate_model_list:list[str]=None,
                 dataset_type: str = "rare",
                 use_reward_model: bool = False,
                 diagnosis_count: int = 1,
                 round_num: int = 2,
                 debate_round_num: int = None,
                 api_base_url:str=None
                 ) -> None:
        self.api_key=api_key
        self.backend=backend
        self.api_base_url=api_base_url
        self.patient_info_list=patient_info_list
        self.presenter_model_list=presenter_model_list
        self.agent_type_list=agent_type_list
        self.debate_model_list=debate_model_list
        self.aggregator_model_name=aggregator_model_name
        self.aggregator_token_number=aggregator_token_number
        self.if_single_chain=if_single_chain
        self.all_patient_info=all_patient_info
        self.dataset_type = dataset_type
        self.use_reward_model = use_reward_model
        # 新参数语义：
        # - diagnosis_count: 诊断个数（1 或 3）
        # - round_num: interact 轮数（默认 2）
        # 兼容旧调用：旧版本使用 round_num 作为诊断个数、debate_round_num 作为 interact 轮数。
        if diagnosis_count in (1, 3):
            self.diagnosis_count = diagnosis_count
        elif round_num in (1, 3):
            self.diagnosis_count = round_num
        else:
            self.diagnosis_count = 1

        if isinstance(debate_round_num, int) and debate_round_num > 0:
            self.round_num = debate_round_num
        elif isinstance(round_num, int) and round_num > 0:
            self.round_num = round_num
        else:
            self.round_num = 2
        self.reward_model = self._init_reward_model()

    def _init_reward_model(self):
        if not self.use_reward_model:
            return None
        reward_model_name = "sfairXC/FsfairX-LLaMA3-RM-v0.1"
        cached = self._reward_model_cache.get(reward_model_name)
        if cached is not None:
            return cached
        try:
            with self._reward_model_lock:
                cached = self._reward_model_cache.get(reward_model_name)
                if cached is not None:
                    return cached
                from reward_model import RewardModel
                model = RewardModel(reward_model=reward_model_name)
                self._reward_model_cache[reward_model_name] = model
                return model
        except Exception as e:
            raise RuntimeError(f"failed to init reward model: {e}") from e

    def debater(self,presenter,debater,patient_info,agent_type):
        debate=Debate(
            model_name_list=[presenter,debater],
            api_key=self.api_key,
            backend=self.backend,
            api_base_url=self.api_base_url,
            agent_type=agent_type,
            agent_names=['presenter','debater'],
            agent_temperatures=[0.7,0.5],
            sleep_time=1,
            prompt_type="question" if self.dataset_type == "question" else "default",
            reward_model=self.reward_model,
            token_number=self.aggregator_token_number,
        )
        debate.init_agent()
        debate.init_prompt()
        single_result=debate.whole_debate(patient_info=patient_info,debate_rounds=self.round_num)
        return single_result
    

    def init_aggregator(self):
        self.aggregator=Api_Agent(
            model_name=self.aggregator_model_name,
            name='Aggregater',
            api_key=self.api_key,
            temperature=0.7,
            token_number=self.aggregator_token_number,
            sleep_time=1,
            backend=self.backend,
            base_url=self.api_base_url
        )


    def init_aggregator_prompt(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        prompt_file = 'agent_prompt_question.json' if self.dataset_type == "question" else 'agent_prompt.json'
        prompt_path = os.path.join(base_dir, 'utils', prompt_file)
        with open(prompt_path,'r',encoding='utf-8') as f:
            prompt=json.load(f)
        aggregator_prompt = prompt['aggregator']['system'].replace("Just give me most likely diagnosis.", "").strip()
        if self.dataset_type != "question":
            if self.diagnosis_count == 3:
                aggregator_prompt += (
                    'Give me the three possible diagnoses'
                )
            else:
                aggregator_prompt += (
                    'Give me the most likely diagnosis'
                )
        self.aggregator.set_meta_prompt(aggregator_prompt)
        patient_info=self.all_patient_info
        if not isinstance(patient_info, str):
            patient_info = json.dumps(patient_info, ensure_ascii=False)
        if self.dataset_type == "question":
            self.aggregator.add_event(f"This is the question and options, it is very important: {patient_info}")
        else:
            self.aggregator.add_event(f"This is the initial patient's information, it is very important: {patient_info}")



    def run_aggregator(self, intermediate_callback=None, agent_start_callback=None, agent_result_callback=None):
        self.init_aggregator()
        self.init_aggregator_prompt()

        total_agents = len(self.presenter_model_list)
        for idx, (presenter, debater, agent_type, patient_info) in enumerate(zip(
            self.presenter_model_list,
            self.debate_model_list,
            self.agent_type_list,
            self.patient_info_list
        )):
            if agent_start_callback is not None:
                agent_start_callback(idx + 1, total_agents, agent_type, presenter)
            single_result = self.debater(presenter=presenter, debater=debater,
                                         agent_type=agent_type, patient_info=patient_info)

            # Push the actual agent result to the UI (non-blocking)
            if agent_result_callback is not None:
                agent_result_callback(idx + 1, total_agents, agent_type, single_result)

            if self.dataset_type == "question":
                self.aggregator.add_event(
                    "The following are possible answers may be correct, it is less important, can only be used as a reference: "
                )
            else:
                self.aggregator.add_event(
                    "The following are possible illnesses may be correct, it is less important, can only be used as a reference: "
                )
            self.aggregator.add_event(single_result)

            # Human-in-the-loop: pause for user feedback after each agent
            if intermediate_callback is not None:
                feedback = intermediate_callback(idx + 1, total_agents, single_result)
                if feedback:
                    self.aggregator.add_event(
                        f"[Expert Feedback on Agent {idx + 1} result]: {feedback}"
                    )

    def get_result(self, timeout=1000, max_attempt=3, intermediate_callback=None, agent_start_callback=None, agent_result_callback=None) -> str:
        self.run_aggregator(
            intermediate_callback=intermediate_callback,
            agent_start_callback=agent_start_callback,
            agent_result_callback=agent_result_callback,
        )
        return self.aggregator.ask(timeout=timeout, max_attempt=max_attempt)


