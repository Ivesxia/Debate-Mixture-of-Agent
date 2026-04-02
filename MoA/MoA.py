import json
import os
import torch
import sys
from MoA.debate.interact import Debate
from MoA.utils.api_agent import Api_Agent
from MoA.to_json_hpo import to_json_hpo
from reward_model import RewardModel
from concurrent.futures import ThreadPoolExecutor, as_completed
import torch
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

class MoA():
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
                 use_reward_model: bool = True
                 ) -> None:
        self.api_key=api_key
        self.backend=backend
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
        self.reward_model = self._init_reward_model()

    def _init_reward_model(self):
        if not self.use_reward_model:
            return None
        try:
            return RewardModel(reward_model="sfairXC/FsfairX-LLaMA3-RM-v0.1")
        except Exception as e:
            print(f"failed to init reward model, skip reward scoring: {e}")
            return None

    def debater(self,presenter,debater,patient_info,agent_type):
        debate=Debate(
            model_name_list=[presenter,debater],
            api_key=self.api_key,
            backend=self.backend,
            agent_type=agent_type,
            agent_names=['presenter','debater'],
            agent_temperatures=[0.7,0.5],
            sleep_time=1,
            prompt_type="question" if self.dataset_type == "question" else "default",
            reward_model=self.reward_model
        )
        debate.init_agent()
        debate.init_prompt()
        single_result=debate.whole_debate(patient_info=patient_info,debate_rounds=2)
        return single_result
    

    def init_aggregator(self):
        self.aggregator=Api_Agent(
            model_name=self.aggregator_model_name,
            name='Aggregater',
            api_key='sk-3mOE2I1R7athPqmrAeKB84Fw1GjaPVYFB74Px3rTuwxwOrwL',
            temperature=0.7,
            token_number=self.aggregator_token_number,
            sleep_time=1,
            backend="uiui"
        )
        print('successfully init aggregator')


    def init_aggregator_prompt(self):
        prompt_path = 'MoA/utils/agent_prompt_question.json' if self.dataset_type == "question" else 'MoA/utils/agent_prompt.json'
        with open(prompt_path,'r',encoding='utf-8') as f:
            prompt=json.load(f)
        aggregator_prompt=prompt['aggregator']['system']
        self.aggregator.set_meta_prompt(aggregator_prompt)
        patient_info=self.all_patient_info
        if not isinstance(patient_info, str):
            patient_info = json.dumps(patient_info, ensure_ascii=False)
        if self.dataset_type == "question":
            self.aggregator.add_event(f"This is the question and options, it is very important: {patient_info}")
        else:
            self.aggregator.add_event(f"This is the initial patient's information, it is very important: {patient_info}")



    def run_aggregator(self):
        self.init_aggregator()
        self.init_aggregator_prompt()

        #并发
        for presenter,debater,agent_type,patient_info in zip(
            self.presenter_model_list,
            self.debate_model_list,
            self.agent_type_list,
            self.patient_info_list
        ):
            single_result=self.debater(presenter=presenter,debater=debater,agent_type=agent_type,patient_info=patient_info)
            if self.dataset_type == "question":
                self.aggregator.add_event(f"The following are possible answers may be correct, it is less important, can only be used as a reference: ")
            else:
                self.aggregator.add_event(f"The following are possible illnesses may be correct, it is less important, can only be used as a reference: ")
            self.aggregator.add_event(single_result)



    def get_result(self, timeout=1000, max_attempt=3) -> str:
        self.run_aggregator()
        return self.aggregator.ask(timeout=timeout, max_attempt=max_attempt)
