"""Attribute custom fields are text; NetBox rejects int/float values."""

from rt2nb.importer.importer import Importer, _text_cf
from rt2nb.importer.state import Resolver, Upserter, compute_patch
from rt2nb.report import Summary, UnmigratedReport


def test_numbers_become_strings():
    assert _text_cf({"cpu_mhz": 2400, "flash_mb": 5.0, "ports": 0, "hw_type": "R730"}) == {
        "cpu_mhz": "2400", "flash_mb": "5.0", "ports": "0", "hw_type": "R730"}


def test_none_and_missing_are_tolerated():
    assert _text_cf(None) == {}
    assert _text_cf({"sw_type": None}) == {"sw_type": None}


def test_stringified_value_is_stable_on_rerun():
    existing = {"custom_fields": {"cpu_mhz": "2400", "flash_mb": "5.0"}}
    desired = {"custom_fields": _text_cf({"cpu_mhz": 2400, "flash_mb": 5.0})}
    assert compute_patch(existing, desired) == {}


class RecordingNB:
    def __init__(self):
        self.created = []

    def get_one(self, endpoint, params):
        return None

    def get_all(self, endpoint, params=None):
        return []

    def create(self, endpoint, data):
        self.created.append((endpoint, data))
        return {**data, "id": len(self.created)}


def _importer(nb, records):
    imp = Importer.__new__(Importer)
    imp.nb = nb
    imp.dry_run = False
    imp.resolver = Resolver(nb)
    imp.up = Upserter(nb, imp.resolver, dry_run=False)
    imp.summary = Summary()
    imp.unmig = UnmigratedReport()
    imp.default_site_key = "default:site"
    imp.default_cluster_key = "default:cluster"
    imp._default_role_id = 1
    imp._default_cluster_type_id = 1
    imp._role_ids = {}
    imp._load = lambda name: records
    return imp


def test_device_and_vm_payloads_carry_string_custom_fields():
    rec = {"rt_key": "object:1", "source_id": 1, "name": "web1",
           "custom_fields": {"cpu_mhz": 2400}}
    for method, endpoint in (("_import_devices", "dcim/devices"),
                             ("_import_vms", "virtualization/virtual-machines")):
        nb = RecordingNB()
        getattr(_importer(nb, [rec]), method)()
        sent = [d for ep, d in nb.created if ep == endpoint]
        assert sent and sent[0]["custom_fields"]["cpu_mhz"] == "2400"
