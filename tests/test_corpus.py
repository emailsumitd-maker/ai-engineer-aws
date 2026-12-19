from aie.corpus import load_attack_docs, load_notes, load_sigma_docs


def test_notes_have_ids_text_and_metadata():
    notes = load_notes()
    assert len(notes) == 20
    one = next(n for n in notes if n["id"] == "SYN-003")
    assert one["metadata"]["platform"] == "linux" and "crontab" in one["text"]


def test_attack_docs_skip_revoked_and_keep_url():
    docs = load_attack_docs("sample")
    assert {d["id"] for d in docs} == {"T1190", "T1059", "T1059.001"}
    assert all(d["metadata"]["url"].startswith("https://attack.mitre.org") for d in docs)


def test_sigma_docs_keep_the_author():
    docs = load_sigma_docs("sample")
    assert docs and docs[0]["metadata"]["author"] == "Course sample"


def test_clean_attack_text_removes_citations_and_links():
    from aie.corpus import clean_attack_text
    raw = ("Adversaries use [Scheduled Task](https://attack.mitre.org/techniques/T1053) "
           "to persist. (Citation: Example Report 2020) They also hide it.")
    want = "Adversaries use Scheduled Task to persist. They also hide it."
    assert clean_attack_text(raw) == want
