
# 安装：pip install transformers torch sentencepiece

from transformers import MarianMTModel, MarianTokenizer
import time

class MarianTranslator:
    """
    Helsinki-NLP 开源翻译模型
    """
    def __init__(self, src_lang='zh', tgt_lang='en'):
        model_name = f'Helsinki-NLP/opus-mt-{src_lang}-{tgt_lang}'

        self.tokenizer = MarianTokenizer.from_pretrained(model_name)
        self.model = MarianMTModel.from_pretrained(model_name)

    def translate(self, text):
        inputs = self.tokenizer(text, return_tensors="pt",
                                padding=True, truncation=True)
        translated = self.model.generate(**inputs)
        result = self.tokenizer.batch_decode(translated, skip_special_tokens=True)
        return result[0]

if __name__ == '__main__':
    # 使用
    translator = MarianTranslator('zh', 'en')
    start = time.time()
    print(translator.translate("今天我身体不舒服， 想请一天年假，去医院看医生， 如有急事， 请电话联系。"))
    end = time.time()
    print(f"耗时: {(end - start) * 1000:.2f} ms")  # 毫秒