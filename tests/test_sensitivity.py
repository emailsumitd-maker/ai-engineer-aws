from aie.sensitivity import level_of


def test_levels():
    assert level_of("Explain CVE scoring")[0] == "public"
    assert level_of("mail bob@example.com")[0] == "internal"
    assert level_of("host 192.168.1.5")[0] == "internal"
    assert level_of("password = abc")[0] == "confidential"
    assert level_of("password = abc, mail bob@example.com")[0] == "confidential"


def test_known_blind_spot_prose_is_labelled_public():
    text = "Acme's board has not been told about last week's breach of the payroll system."
    assert level_of(text)[0] == "public"      # a pattern labeller cannot read meaning
