import json
import os
from ..utils.api_agent import Api_Agent
from typing import Optional

class Debate():
    def __init__(self,
            model_name_list:list[str],
            api_key:str,
            backend:str,
            agent_type:str,
            agent_names: list[str],
            agent_temperatures: list[float] = None,
            sleep_time:float=0,
            prompt_type: str = "default",
            reward_model=None,
            token_number: Optional[int] = None,
            api_base_url: Optional[str] = None,
                 ) -> None:

        self.model_name_list=model_name_list
        self.api_key=api_key
        self.agent_names=agent_names
        self.agent_type=agent_type
        self.agent_temperatures=agent_temperatures
        self.sleep_time=sleep_time
        self.backend=backend
        self.api_base_url = api_base_url
        self.prompt_type = prompt_type
        self.reward_model = reward_model
        self.token_number = token_number
        self.presenter_reward_score = None
        self.agent_number = sum(m is not None for m in model_name_list)
        self.player=[]


    def init_agent(self):
        if self.agent_temperatures is None:
            self.agent_temperatures = [0.7] * self.agent_number
        self.player=[Api_Agent(model_name=model_name, 
                           name=name, 
                           api_key=self.api_key,
                           temperature=temperature,
                           token_number=self.token_number,
                           sleep_time=self.sleep_time,
                           backend=self.backend,
                           base_url=self.api_base_url) 
                           for model_name,name,temperature in zip(
                               self.model_name_list,
                               self.agent_names,
                               self.agent_temperatures
                               )
                               if model_name is not None]
        
        self.presenter=self.player[0]
        print('successfully init agent')


    def init_prompt(self):
        prompt_file = 'agent_prompt_question.json' if self.prompt_type == "question" else 'agent_prompt.json'
        prompt_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'utils',
            prompt_file,
        )
        with open(prompt_path, 'r', encoding='utf-8') as f:
            prompt=json.load(f)
        presenter_prompt=prompt[self.agent_type]['presenter_agent']['system']
        other_prompt=prompt[self.agent_type]['other_agent']['system']

        self.presenter.set_meta_prompt(presenter_prompt)
        for player in self.player[1:]:
            player.set_meta_prompt(other_prompt)
        print('successfully init prompt')


    def single_debate_round(self, round_index: int):
        # Presenter always answers
        self.presenter.add_event(self.patient_info)
        
        self.presenter_one_ans = self.presenter.ask()

        # Debater only responds in the first round
        if round_index == 0 and len(self.player) > 1:
            debater_input = self.presenter_one_ans
            reward_score = self._score_presenter_answer(self.patient_info, self.presenter_one_ans)
            if reward_score is not None:
                self.presenter_reward_score = reward_score
                debater_input = (
                    f"Presenter answer:\n{self.presenter_one_ans}\n\n"
                    f"Reward model score (sfairXC/FsfairX-LLaMA3-RM-v0.1): {reward_score:.6f}\n"
                    "Please use both the answer and score as reference when responding."
                )
            for player in self.player[1:]:
                player.add_event(debater_input)
                debate_ans = player.ask()
                self.presenter.add_event(debate_ans)


    def _score_presenter_answer(self, prompt, answer):
        if self.reward_model is None:
            return None
        if not isinstance(prompt, str):
            prompt = json.dumps(prompt, ensure_ascii=False)
        try:
            scores = self.reward_model.perform_rm([(prompt, answer)])
            if not scores:
                return None
            return float(scores[0])
        except Exception as e:
            print(f"failed to compute reward score, skip this round: {e}")
            return None


    def whole_debate(self, patient_info, debate_rounds):
        self.patient_info = patient_info
        self.presenter.add_event(patient_info)
        for player in self.player[1:]:
            player.add_event(patient_info)

        for round_index in range(debate_rounds):
            self.single_debate_round(round_index)

        return self.presenter_one_ans

