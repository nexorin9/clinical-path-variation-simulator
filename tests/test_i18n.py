"""i18n 多语言支持测试"""

import pytest
from src.i18n import (
    Language,
    set_language,
    get_language,
    t,
    t_variation_type,
    t_severity,
    VariationTypeLabels,
    SeverityLabels,
    ReportLabels,
)


class TestLanguageEnum:
    """语言枚举测试"""

    def test_language_values(self):
        """测试语言枚举值"""
        assert Language.ZH.value == "zh"
        assert Language.EN.value == "en"

    def test_language_from_string(self):
        """测试从字符串创建语言枚举"""
        lang = Language("zh")
        assert lang == Language.ZH
        lang = Language("en")
        assert lang == Language.EN


class TestSetGetLanguage:
    """语言设置和获取测试"""

    def test_set_and_get_language(self):
        """测试设置和获取语言"""
        original_lang = get_language()
        try:
            set_language(Language.EN)
            assert get_language() == Language.EN

            set_language("zh")
            assert get_language() == Language.ZH
        finally:
            set_language(original_lang)


class TestVariationTypeLabels:
    """变异类型标签测试"""

    def test_zh_labels(self):
        """测试中文变异类型标签"""
        assert VariationTypeLabels.get("MISSING", Language.ZH) == "缺失"
        assert VariationTypeLabels.get("DELAYED", Language.ZH) == "延迟"
        assert VariationTypeLabels.get("EXTRA", Language.ZH) == "额外"
        assert VariationTypeLabels.get("REORDERED", Language.ZH) == "顺序错误"
        assert VariationTypeLabels.get("TIME_WINDOW", Language.ZH) == "时间窗口"

    def test_en_labels(self):
        """测试英文变异类型标签"""
        assert VariationTypeLabels.get("MISSING", Language.EN) == "Missing"
        assert VariationTypeLabels.get("DELAYED", Language.EN) == "Delayed"
        assert VariationTypeLabels.get("EXTRA", Language.EN) == "Extra"
        assert VariationTypeLabels.get("REORDERED", Language.EN) == "Reordered"
        assert VariationTypeLabels.get("TIME_WINDOW", Language.EN) == "Time Window"

    def test_case_insensitive(self):
        """测试大小写不敏感"""
        assert VariationTypeLabels.get("missing", Language.EN) == "Missing"
        assert VariationTypeLabels.get("Missing", Language.EN) == "Missing"


class TestSeverityLabels:
    """严重程度标签测试"""

    def test_zh_labels(self):
        """测试中文严重程度标签"""
        assert SeverityLabels.get("reasonable", Language.ZH) == "合理变异"
        assert SeverityLabels.get("execution_miss", Language.ZH) == "执行遗漏"
        assert SeverityLabels.get("quality_issue", Language.ZH) == "疑似质控问题"

    def test_en_labels(self):
        """测试英文严重程度标签"""
        assert SeverityLabels.get("reasonable", Language.EN) == "Reasonable Variation"
        assert SeverityLabels.get("execution_miss", Language.EN) == "Execution Miss"
        assert SeverityLabels.get("quality_issue", Language.EN) == "Quality Issue"


class TestReportLabels:
    """报告通用标签测试"""

    def test_zh_labels(self):
        """测试中文报告标签"""
        assert ReportLabels.get("patient_id", Language.ZH) == "患者ID"
        assert ReportLabels.get("path_name", Language.ZH) == "路径名称"
        assert ReportLabels.get("completion_rate", Language.ZH) == "完成率"
        assert ReportLabels.get("total_variations", Language.ZH) == "变异总数"

    def test_en_labels(self):
        """测试英文报告标签"""
        assert ReportLabels.get("patient_id", Language.EN) == "Patient ID"
        assert ReportLabels.get("path_name", Language.EN) == "Path Name"
        assert ReportLabels.get("completion_rate", Language.EN) == "Completion Rate"
        assert ReportLabels.get("total_variations", Language.EN) == "Total Variations"


class TestTFunction:
    """t() 翻译函数测试"""

    def test_t_with_zh(self):
        """测试中文翻译"""
        set_language(Language.ZH)
        assert t("patient_id") == "患者ID"
        assert t("path_name") == "路径名称"

    def test_t_with_en(self):
        """测试英文翻译"""
        set_language(Language.EN)
        assert t("patient_id") == "Patient ID"
        assert t("path_name") == "Path Name"

    def test_t_with_lang_param(self):
        """测试传入 lang 参数"""
        assert t("patient_id", Language.ZH) == "患者ID"
        assert t("patient_id", Language.EN) == "Patient ID"

    def test_t_unknown_key(self):
        """测试未知键返回键名本身"""
        assert t("unknown_key") == "unknown_key"
        assert t("unknown_key", Language.EN) == "unknown_key"


class TestTVariationType:
    """t_variation_type() 函数测试"""

    def test_zh(self):
        """测试中文"""
        set_language(Language.ZH)
        assert t_variation_type("MISSING") == "缺失"
        assert t_variation_type("DELAYED") == "延迟"

    def test_en(self):
        """测试英文"""
        set_language(Language.EN)
        assert t_variation_type("MISSING") == "Missing"
        assert t_variation_type("DELAYED") == "Delayed"


class TestTSeverity:
    """t_severity() 函数测试"""

    def test_zh(self):
        """测试中文"""
        set_language(Language.ZH)
        assert t_severity("reasonable") == "合理变异"
        assert t_severity("execution_miss") == "执行遗漏"
        assert t_severity("quality_issue") == "疑似质控问题"

    def test_en(self):
        """测试英文"""
        set_language(Language.EN)
        assert t_severity("reasonable") == "Reasonable Variation"
        assert t_severity("execution_miss") == "Execution Miss"
        assert t_severity("quality_issue") == "Quality Issue"


class TestIntegration:
    """集成测试"""

    def test_language_switch_affects_all(self):
        """测试语言切换影响所有翻译函数"""
        original_lang = get_language()
        try:
            set_language(Language.ZH)
            assert t("patient_id") == "患者ID"
            assert t_variation_type("MISSING") == "缺失"
            assert t_severity("reasonable") == "合理变异"

            set_language(Language.EN)
            assert t("patient_id") == "Patient ID"
            assert t_variation_type("MISSING") == "Missing"
            assert t_severity("reasonable") == "Reasonable Variation"
        finally:
            set_language(original_lang)