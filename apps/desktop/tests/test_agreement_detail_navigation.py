import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.views.agreement_detail_view import build_agreement_detail_view


class _FakePage:
    def run_thread(self, handler):
        return None

    def update(self):
        return None


def _back_target(tenant_id=None, back_property=None):
    calls = []

    def go(view, **kwargs):
        calls.append((view, kwargs))

    page = _FakePage()
    state = {"base_url": "http://example", "token": "token"}
    view = build_agreement_detail_view(
        page, state, go, 1, tenant_id=tenant_id, back_property=back_property
    )
    view.controls[0].controls[0].on_click(None)
    return calls


def test_back_goes_to_tenant_when_opened_from_tenant():
    calls = _back_target(tenant_id=5)
    assert calls == [("tenant_detail", {"tenant_id": 5})]


def test_back_goes_to_property_when_opened_from_property():
    calls = _back_target(back_property=7)
    assert calls == [("property_detail", {"property_id": 7})]


def test_back_goes_to_properties_otherwise():
    calls = _back_target()
    assert calls == [("properties", {})]