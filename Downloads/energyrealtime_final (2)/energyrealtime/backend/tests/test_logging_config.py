import json
import logging

from app.logging_config import JSONFormatter


def _make_record(msg, level=logging.INFO, extra=None):
    record = logging.LogRecord(
        name="test.logger", level=level, pathname=__file__, lineno=1,
        msg=msg, args=(), exc_info=None,
    )
    for key, value in (extra or {}).items():
        setattr(record, key, value)
    return record


def test_formatter_produces_valid_json():
    formatter = JSONFormatter()
    record = _make_record("mesure ingérée")
    output = formatter.format(record)
    parsed = json.loads(output)  # ne doit pas lever
    assert parsed["message"] == "mesure ingérée"
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "test.logger"
    assert "timestamp" in parsed


def test_formatter_includes_ctx_prefixed_extra_fields():
    formatter = JSONFormatter()
    record = _make_record("alerte", extra={"ctx_niveau": "critical", "ctx_valeur_kw": 0.0})
    parsed = json.loads(formatter.format(record))
    assert parsed["niveau"] == "critical"
    assert parsed["valeur_kw"] == 0.0


def test_formatter_ignores_non_ctx_extra_fields():
    formatter = JSONFormatter()
    record = _make_record("test", extra={"random_internal_field": "should not appear"})
    parsed = json.loads(formatter.format(record))
    assert "random_internal_field" not in parsed


def test_formatter_includes_exception_traceback():
    formatter = JSONFormatter()
    try:
        raise ValueError("erreur de test")
    except ValueError:
        import sys
        record = logging.LogRecord(
            name="test", level=logging.ERROR, pathname=__file__, lineno=1,
            msg="erreur survenue", args=(), exc_info=sys.exc_info(),
        )
    parsed = json.loads(formatter.format(record))
    assert "exception" in parsed
    assert "ValueError" in parsed["exception"]
