


# 安装：pip install googletrans==4.0.0-rc1

from googletrans  import Translator, LANGUAGES
import time

translator = Translator()

def free_google_translate(text, dest='en'):
    """
    非官方 API，可能被封 IP
    """
    try:
        result = translator.translate(text, dest=dest)
        return {
            'original': text,
            'translated': result.text,
            'source': result.src,
            'pronunciation': result.pronunciation
        }
    except Exception as e:
        print(f"Error: {e}")
        return None

# 批量翻译
def batch_translate(texts, dest='en'):
    results = translator.translate(texts, dest=dest)
    return [r.text for r in results]

# 语言检测
def detect_lang(text):
    detection = translator.detect(text)
    return detection.lang, detection.confidence


if __name__ == '__main__':
    # 使用
    start = time.time()
    print(free_google_translate("今天我身体不舒服， 想请一天年假，去医院看医生， 如有急事， 请电话联系。", "en"))
    end = time.time()
    print(f"耗时: {(end - start) * 1000:.2f} ms")  # 毫秒
    print(detect_lang("这是一段中文"))