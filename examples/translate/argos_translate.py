
# 安装：pip install argostranslate

import argostranslate.package
import argostranslate.translate
import time



def setup_argos():
    """下载语言包（首次运行）"""
    argostranslate.package.update_package_index()
    available = argostranslate.package.get_available_packages()

    # 安装中文→英文
    zh_en = next((p for p in available if p.from_code == 'zh' and p.to_code == 'en'), None)
    if zh_en:
        argostranslate.package.install_from_path(zh_en.download())
        print("Installed: zh -> en")


def argos_translate(text, from_lang='zh', to_lang='en'):
    """
    完全离线翻译，无需网络
    """
    translated = argostranslate.translate.translate(text, from_lang, to_lang)
    return translated



if __name__ == '__main__':
    # 使用
    # setup_argos()  # 首次运行
    start = time.time()
    print(argos_translate("今天我身体不舒服， 想请一天年假，去医院看医生， 如有急事， 请电话联系。", 'zh', 'en'))
    end = time.time()
    print(f"耗时: {(end - start) * 1000:.2f} ms")  # 毫秒
    # "Red Bull Vitamin Drink"