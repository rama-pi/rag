import requests
import ollama

from framework.base_classes import Model

class OllamaModel(Model, model_name="gpt-oss:20b", model_modes=['stream', 'nostream']):
# model adapter 
# prompt_eval_count - The number of input tokens the model processed before it started generating an answer
# eval_count - The number of output tokens the model generated.
    #stateless
    def __init__(self, model_name: str, model_mode: str):
        self.model_name = model_name
        self.model_mode = model_mode
        # grab the model parameters
        try:
            response = requests.post(
                "http://localhost:11434/api/show",
                json={"model": self.model_name},
                timeout=30
                )
            response.raise_for_status()
            if response is not None:
                model_info = response.json()['model_info']
                architecture = model_info['general.architecture']
                self.context_size = model_info[f'{architecture}.context_length']
        except requests.RequestException as e:
            raise RuntimeError(
                    f"Failed to retrieve parameters for {self.model_name}"
                    ) from e
    def ask(self, messages):
        answer = ''
        try:
            if self.model_mode == 'stream':
                stream = ollama.chat(
                        model = self.model_name,
                        messages = messages,
                        stream = True
                        )
                for chunk in stream:
                    print(chunk['message']['content'], end='', flush=True)
                    answer += chunk['message']['content']
                print()
                return answer
            elif self.model_mode == 'nostream':
                # not currently validating if other is nostream mode
                answer = ollama.chat(
                        model=self.model_name,
                        messages=messages,
                        stream=False
                    )
                print(answer['message']['content'])
                print(f"Token counts: input = {answer['prompt_eval_count']} output = {answer['eval_count']}")
                print(f"Eval time: input = {answer['prompt_eval_duration']} output = {answer['eval_duration']}")
                return answer['message']['content']
            else:
                raise ValueError(
                        f"Unsupported model mode: {self.model_mode}"
                    )
        except Exception as e:
                print(f"Error connecting to Ollama: {e}")
                print("Double check that the Ollama app or server is running in the background!")
