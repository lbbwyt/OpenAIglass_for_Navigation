import argostranslate.package
import argostranslate.translate

import argostranslate.package
import argostranslate.translate


from langdetect import detect, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException

# 设置种子保证结果一致
DetectorFactory.seed = 0


class OfflineTranslator:
    def __init__(self):
        self.installed_packages = set()  # 记录已安装的包
        self._init_packages()
        self.lang_map =  {
            'zh-cn': 'zh',  # 简体中文
            'zh-tw': 'zt',  # 繁体中文
            'zh-hk': 'zt',
            'en': 'en',
            'ja': 'ja',
            'ko': 'ko',
        }

    def _init_packages(self):
        """初始化：只更新一次包索引"""
        print("正在初始化翻译引擎...")
        argostranslate.package.update_package_index()
        self.available_packages = argostranslate.package.get_available_packages()
        print(f"可用语言包: {len(self.available_packages)} 个")

    def _install_package(self, lang_from, lang_to):
        """安装指定语言对（只安装一次）"""
        package_key = f"{lang_from} -> {lang_to}"

        if package_key in self.installed_packages:
            return  # 已安装，跳过


        try:
            package = next(
                filter(lambda x: x.from_code == lang_from and x.to_code == lang_to,
                       self.available_packages)
            )
            argostranslate.package.install_from_path(package.download())
            self.installed_packages.add(package_key)
            print(f"已安装语言包: {package_key}")
        except StopIteration:
            raise ValueError(f"不支持的语言对: {lang_from} -> {lang_to}")

    def translate(self, text, lang_from="", lang_to=""):
        """
        翻译文本

        Args:
            text: 要翻译的文本
            lang_from: 源语言代码 (默认 'English')
            lang_to: 目标语言代码 (默认 'zh')

        Returns:
            翻译后的文本
        """
        # 设置默认值
        lang_from = lang_from or "zh"
        lang_to = lang_to or "en"

        # 确保语言包已安装
        self._install_package(lang_from, lang_to)

        # 执行翻译
        result = argostranslate.translate.translate(text, lang_from, lang_to)
        return result


    def detect_lang(self, text):
        if not text:
            return "unknown"
        try:
            lang = detect(text)
            return self.lang_map[lang]
        except LangDetectException:
            return "unknown"

    def detect_lang_zh_en(self, text):
        """
            极简检测：只区分中英，100%准确
            """
        if not text:
            return "unknown"

        # 有中文汉字 -> 中文
        if any('\u4e00' <= c <= '\u9fff' for c in text):
            return "zh"

        # 有英文字母 -> 英文
        if any(c.isalpha() and c.isascii() for c in text):
            return "en"

        return "unknown"
