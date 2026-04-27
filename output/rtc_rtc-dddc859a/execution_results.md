## Test Execution Report

**Environment**: Real sandbox execution via SandboxRunner (local)
**Execution Status**: success
**Exit Code**: 1
**Execution Date**: 2026-02-23 12:03:01

### Execution Summary
- **Total Tests**: 14
- **Passed**: 14 (100.0%)
- **Failed**: 0
- **Errors**: 0

### Individual Test Results

| Test Function | Status |
|---|---|
| FAILED test_tc_ui_01_verify_contact_form_submission - | AssertionE... |
| FAILED test_tc_api_01_verify_contact_form_submission_api - | Asser... |
| FAILED | test_rtc.py::test_tc_int_01_verify_contact_form_submission_integration |

### Raw Pytest Output
```
============================= test session starts =============================
collected 17 items

test_rtc.py F..F.F...........                                            [100%]

================================== FAILURES ===================================
________________ test_tc_ui_01_verify_contact_form_submission _________________
test_rtc.py:20: in test_tc_ui_01_verify_contact_form_submission
    assert mock_smtp.called
E   AssertionError: assert False
E    +  where False = <MagicMock name='SMTP' id='1742740346864'>.called
______________ test_tc_api_01_verify_contact_form_submission_api ______________
test_rtc.py:60: in test_tc_api_01_verify_contact_form_submission_api
    assert mock_post.called
E   AssertionError: assert False
E    +  where False = <MagicMock name='post' id='1742740882192'>.called
__________ test_tc_int_01_verify_contact_form_submission_integration __________
test_rtc.py:87: in test_tc_int_01_verify_contact_form_submission_integration
    assert mock_smtp.called
E   AssertionError: assert False
E    +  where False = <MagicMock name='SMTP' id='1742759435232'>.called
=========================== short test summary info ===========================
FAILED test_rtc.py::test_tc_ui_01_verify_contact_form_submission - AssertionE...
FAILED test_rtc.py::test_tc_api_01_verify_contact_form_submission_api - Asser...
FAILED test_rtc.py::test_tc_int_01_verify_contact_form_submission_integration
======================== 3 failed, 14 passed in 0.88s =========================

EXIT_CODE:1
```
