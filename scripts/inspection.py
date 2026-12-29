"""Audit QIF associations and candidate MTConnect trace numbers in archive 9101."""

import argparse
from collections import Counter
from enum import IntEnum
from pathlib import Path
import re
import tarfile
from typing import NamedTuple
import xml.etree.ElementTree as ET


class Component(IntEnum):
    BOX = 1
    COVER = 2
    PLATE = 3


class Stage(IntEnum):
    FAIR = 1
    INCOMING = 2


class Issue(NamedTuple):
    owner: int
    field: str
    declared: int
    supplied: int


class Reading(NamedTuple):
    id: int
    item: int
    status: str
    feature_actuals: tuple[int, ...]


class Result(NamedTuple):
    id: int
    components: tuple[int, ...]
    features: dict[int, int]  # Feature actual to feature item within this result
    readings: tuple[Reading, ...]


class Document(NamedTuple):
    components: dict[int, str | None]  # Actual component to original serial
    intended: dict[int, tuple[int, ...] | None]
    results: tuple[Result, ...]
    issues: tuple[Issue, ...]

    def orphans(self) -> set[int]:
        return self.components.keys() - {i for r in self.results for i in r.components}

    def statuses(self) -> Counter[str]:
        return Counter(a.status for r in self.results for a in r.readings)


def number(value: str | None) -> int:
    if value is None or not re.fullmatch(r"[0-9]+", value.strip()) or int(value) < 1:
        raise ValueError(f"expected a positive QIF integer, got {value!r}")
    return int(value)


def read_qif(data: bytes) -> Document:
    """Resolve the two inspected reference paths within one QIF 2.1 document."""
    root = ET.fromstring(data)
    ns = "{http://qifstandards.org/xsd/qif2}"
    if root.tag != ns + "QIFDocument" or root.get("versionQIF") != "2.1.0":
        raise ValueError("expected QIF 2.1.0")
    seen = set()
    for element in root.iter():
        if not element.tag.startswith(ns):
            raise ValueError("unexpected namespace in QIF document")
        element.tag = element.tag.removeprefix(ns)
        if "id" in element.attrib:
            key = number(element.get("id"))
            if key in seen:
                raise ValueError(f"duplicate QIF definition {key}")
            seen.add(key)

    issues = []

    def definitions(parent, path, suffix):
        for element in parent.findall(path):
            if not element.tag.endswith(suffix):
                raise ValueError(f"unexpected {element.tag} under {path}")
            yield number(element.get("id")), element

    def link(node, field, targets):
        fields = node.findall(field)
        if len(fields) != 1 or (key := number(fields[0].text)) not in targets:
            raise ValueError(f"missing, repeated or dangling {field}")
        return key

    def links(node, field, targets):
        lists = node.findall(field)
        if not lists:
            return None
        if len(lists) != 1 or any(x.tag != "Id" for x in lists[0]):
            raise ValueError(f"malformed {field}")
        ids = tuple(number(x.text) for x in lists[0])
        if len(ids) != len(set(ids)) or any(key not in targets for key in ids):
            raise ValueError(f"duplicate or dangling {field}")
        declared = number(lists[0].get("n"))
        if declared != len(ids):
            issues.append(Issue(number(node.get("id")), field, declared, len(ids)))
        return ids

    feature_items = {i for i, _ in definitions(root, "Features/FeatureItems/*", "FeatureItem")}
    intended = {i: links(node, "FeatureItemIds", feature_items)
                for i, node in definitions(root, "Characteristics/CharacteristicItems/*",
                                           "CharacteristicItem")}
    scope = "MeasurementsResults/"
    components = {}
    for i, node in definitions(root, scope + "ActualComponentSets/ActualComponentSet/*",
                               "ActualComponent"):
        if len(node.findall("SerialNumber")) > 1:
            raise ValueError(f"multiple serials on component {i}")
        components[i] = node.findtext("SerialNumber") or None

    results = []
    for i, node in definitions(root, scope + "MeasurementResultsSet/*", "MeasurementResults"):
        actuals = links(node, "ActualComponentIds", components)
        if actuals is None:
            raise ValueError(f"missing ActualComponentIds on result {i}")
        features = {j: link(f, "FeatureItemId", feature_items)
                    for j, f in definitions(node, "MeasuredFeatures/FeatureActuals/*",
                                            "FeatureActual")}
        readings = []
        for j, a in definitions(node, "MeasuredCharacteristics/CharacteristicActuals/*",
                                 "CharacteristicActual"):
            statuses = a.findall("Status/CharacteristicStatusEnum")
            if len(statuses) != 1 or not statuses[0].text:
                raise ValueError(f"missing or repeated status on actual {j}")
            readings.append(Reading(j, link(a, "CharacteristicItemId", intended),
                                    statuses[0].text, links(a, "FeatureActualIds", features) or ()))
        results.append(Result(i, actuals, features, tuple(readings)))
    if not results:
        raise ValueError("no measurement results")
    return Document(components, intended, tuple(results), tuple(issues))


class Coverage(NamedTuple):
    ordered: tuple[int | None, ...]
    gaps: set[int]
    ambiguous: set[int]
    extra: set[int]


def coverage(doc: Document, traces: set[int], stage: Stage) -> Coverage:
    """Compare numerals only. Neither ordering nor a unique numeral establishes identity."""
    pattern = r"([0-9]+)" if stage == Stage.FAIR else r"[A-Z_]+_A([0-9]+)_.+"
    ordered = []
    ambiguous = set()
    for result in doc.results:
        for i in result.components:
            match = re.fullmatch(pattern, doc.components[i] or "")
            value = int(match[1]) if match else None
            ordered.append(value)
            if value is not None and len(result.components) > 1:
                ambiguous.add(value)
    counts = Counter(i for i in ordered if i is not None)
    ambiguous.update(i for i in counts if counts[i] > 1)
    return Coverage(tuple(ordered), traces - counts.keys(), ambiguous, counts.keys() - traces)


def read_archive(path: Path):
    docs = {}
    traces = {c: set() for c in Component}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            parts = member.name.split("/")
            if len(parts) != 5 or parts[1:3] != ["tdp", "mtc"] or not member.isfile():
                continue
            folder, name = parts[-2:]
            if folder == "MTConnect":
                trace = re.fullmatch(r"(Box|Cover|Plate)-Hurco[0-9]+-([0-9]+)of20\.xml", name)
                if trace:
                    slots = traces[Component[trace[1].upper()]]
                    slot = int(trace[2])
                    if slot in slots:
                        raise ValueError("duplicate MTConnect trace number")
                    slots.add(slot)
                continue
            if folder == "FAIR":
                stage = Stage.FAIR
                match = re.fullmatch(r".+ (Box|Cover|Plate)_Results\.qif", name)
            elif folder == "QIF-IncomingInspection":
                stage = Stage.INCOMING
                match = re.fullmatch(r"(Box|Cover|Plate)Results_[0-9]+_samples\.QIF", name)
            else:
                continue
            if match:
                key = Component[match[1].upper()], stage
                if key in docs:
                    raise ValueError("duplicate inspection document")
                with archive.extractfile(member) as stream:
                    docs[key] = read_qif(stream.read())
    if set(docs) != {(c, s) for c in Component for s in Stage}:
        raise ValueError("incomplete set of inspection documents")
    if any(slots != set(range(1, 21)) for slots in traces.values()):
        raise ValueError("unexpected MTConnect trace numbers")
    return docs, traces


def report(docs, traces) -> str:
    lines = ["9101  trace-to-inspection mapping unverified, no joins performed",
             "component stage results components serials PASS FAIL other first4 gaps ambiguous extra orphans"]
    for (part, stage), doc in sorted(docs.items()):
        audit = coverage(doc, traces[part], stage)
        status = doc.statuses()
        other = status.total() - status["PASS"] - status["FAIL"]
        serials = sum(v is not None for v in doc.components.values())
        groups = [audit.ordered[:4], sorted(audit.gaps), sorted(audit.ambiguous),
                  sorted(audit.extra), sorted(doc.orphans())]
        values = [",".join(str(x) if x is not None else "?" for x in g) or "-" for g in groups]
        lines.append(f"{part.name} {stage.name} {len(doc.results)} {len(doc.components)} "
                     f"{serials} {status['PASS']} {status['FAIL']} {other} " + " ".join(values))
        for r in doc.results:
            if len(r.components) > 1:
                ids = ",".join(map(str, r.components))
                lines.append(f"  result {r.id} references components {ids}")
        for issue in doc.issues:
            lines.append(f"  {issue.field} on {issue.owner} declares {issue.declared}, "
                         f"supplies {issue.supplied}")
            if issue.field == "FeatureItemIds":
                for r in doc.results:
                    for a in r.readings:
                        if a.item == issue.owner:
                            for f in a.feature_actuals:
                                lines.append(f"  result {r.id} actual {a.id} {a.status} "
                                             f"feature actual {f} measured item {r.features[f]}")
    return "\n".join(lines)


def main():
    from scripts.corpus import verified_path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(report(*read_archive(verified_path(9101))))
    except (OSError, ValueError, tarfile.TarError, ET.ParseError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
