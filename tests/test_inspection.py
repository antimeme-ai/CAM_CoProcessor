"""Small independent QIF fixtures plus an opt-in check against the pinned archive."""

import io
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from collections import Counter

from scripts import inspection as q


def fixture(serials=("13", "7", None), order=(0, 1, 2)):
    components = []
    for index in order:
        serial = serials[index]
        tag = f"<SerialNumber>{serial}</SerialNumber>" if serial is not None else ""
        components.append(f'<ActualComponent id="{10 + index}">{tag}</ActualComponent>')
    return f"""<QIFDocument xmlns="http://qifstandards.org/xsd/qif2" versionQIF="2.1.0">
    <Features><FeatureItems n="1"><PlaneFeatureItem id="4"/></FeatureItems></Features>
    <Characteristics><CharacteristicItems n="1">
      <FlatnessCharacteristicItem id="5"><FeatureItemIds n="1"/></FlatnessCharacteristicItem>
    </CharacteristicItems></Characteristics>
    <MeasurementsResults><MeasurementResultsSet n="2">
      <MeasurementResults id="20">
        <MeasuredFeatures><FeatureActuals n="1">
          <PlaneFeatureActual id="6"><FeatureItemId>4</FeatureItemId></PlaneFeatureActual>
        </FeatureActuals></MeasuredFeatures>
        <MeasuredCharacteristics><CharacteristicActuals n="2">
          <FlatnessCharacteristicActual id="7">
            <Status><CharacteristicStatusEnum>PASS</CharacteristicStatusEnum></Status>
            <CharacteristicItemId>5</CharacteristicItemId>
            <FeatureActualIds n="1"><Id>6</Id></FeatureActualIds>
          </FlatnessCharacteristicActual>
          <FlatnessCharacteristicActual id="8">
            <Status><CharacteristicStatusEnum>FAIL</CharacteristicStatusEnum></Status>
            <CharacteristicItemId>5</CharacteristicItemId>
          </FlatnessCharacteristicActual>
        </CharacteristicActuals></MeasuredCharacteristics>
        <ActualComponentIds n="1"><Id>10</Id></ActualComponentIds>
      </MeasurementResults>
      <MeasurementResults id="21">
        <InspectionStatus><InspectionStatusEnum>FAIL</InspectionStatusEnum></InspectionStatus>
        <ActualComponentIds n="1"><Id>11</Id></ActualComponentIds>
      </MeasurementResults>
    </MeasurementResultsSet>
    <ActualComponentSets n="1"><ActualComponentSet n="3">{''.join(components)}</ActualComponentSet>
    </ActualComponentSets></MeasurementsResults></QIFDocument>""".encode()


class ReferenceTests(unittest.TestCase):
    def test_scoped_repeated_observations_and_unresolved_intent(self):
        doc = q.read_qif(fixture())
        first = doc.results[0]
        self.assertEqual((first.id, first.components), (20, (10,)))
        self.assertEqual([(a.id, a.item, a.status) for a in first.readings],
                         [(7, 5, "PASS"), (8, 5, "FAIL")])
        self.assertEqual(first.readings[0].feature_actuals, (6,))
        self.assertEqual(first.features, {6: 4})
        self.assertEqual(doc.intended[5], ())
        self.assertEqual(doc.issues, (q.Issue(5, "FeatureItemIds", 1, 0),))
        self.assertEqual(doc.statuses(), {"PASS": 1, "FAIL": 1})
        self.assertEqual(doc.orphans(), {12})

    def test_measurement_with_two_components_is_counted_once(self):
        raw = fixture().replace(b'<ActualComponentIds n="1"><Id>10</Id>',
                                b'<ActualComponentIds n="2"><Id>10</Id><Id>12</Id>')
        doc = q.read_qif(raw)
        self.assertEqual(doc.results[0].components, (10, 12))
        self.assertEqual(doc.orphans(), set())
        self.assertEqual(doc.statuses(), {"PASS": 1, "FAIL": 1})
        audit = q.coverage(doc, {7, 13}, q.Stage.FAIR)
        self.assertEqual((audit.ordered, audit.ambiguous), ((13, None, 7), {13}))
        output = q.report({(q.Component.PLATE, q.Stage.FAIR): doc}, {q.Component.PLATE: {7, 13}})
        self.assertIn("result 20 references components 10,12", output)

    def test_permutation_and_missing_serial(self):
        expected = q.read_qif(fixture())
        self.assertEqual(expected, q.read_qif(fixture(order=(2, 1, 0))))
        audit = q.coverage(expected, {1, 7, 13}, q.Stage.FAIR)
        self.assertEqual(audit.ordered, (13, 7))
        self.assertEqual(audit.gaps, {1})
        missing = q.read_qif(fixture(("13", None, "7")))
        self.assertEqual(q.coverage(missing, {7, 13}, q.Stage.FAIR).ordered, (13, None))
        self.assertEqual(missing.orphans(), {12})

    def test_serial_collisions_and_unknown_format(self):
        dup = q.read_qif(fixture(("A_A03_X", "B_A3_Y", None)))
        audit = q.coverage(dup, {1, 2, 3}, q.Stage.INCOMING)
        self.assertEqual(audit.ambiguous, {3})
        self.assertEqual(audit.gaps, {1, 2})
        odd = q.read_qif(fixture(("run7", "99", None)))
        audit = q.coverage(odd, {7}, q.Stage.FAIR)
        self.assertEqual((audit.ordered, audit.extra), ((None, 99), {99}))

    def test_distinguish_absent_and_valid_feature_lists(self):
        raw = fixture()
        tag = b'<FeatureItemIds n="1"/>'
        absent = q.read_qif(raw.replace(tag, b""))
        self.assertIsNone(absent.intended[5])
        self.assertEqual(absent.issues, ())
        valid = q.read_qif(raw.replace(tag, b'<FeatureItemIds n="1"><Id>4</Id></FeatureItemIds>'))
        self.assertEqual(valid.intended[5], (4,))
        self.assertEqual(valid.issues, ())

    def test_count_mismatch_on_other_reference_lists(self):
        altered = fixture().replace(b'ActualComponentIds n="1"', b'ActualComponentIds n="2"', 1)
        altered = altered.replace(b'FeatureActualIds n="1"', b'FeatureActualIds n="2"')
        self.assertCountEqual(q.read_qif(altered).issues,
                              [q.Issue(20, "ActualComponentIds", 2, 1),
                               q.Issue(7, "FeatureActualIds", 2, 1),
                               q.Issue(5, "FeatureItemIds", 1, 0)])

    def test_reject_ambiguous_and_dangling_references(self):
        for old, new in [
            (b"/xsd/qif2", b"/xsd/qif3"),
            (b'id="11"', b'id="10"'),
            (b'id="8"', b'id="7"'),
            (b'<Id>10</Id>', b'<Id>4</Id>'),
            (b'<Id>6</Id>', b'<Id>10</Id>'),
            (b'<FeatureItemId>4', b'<FeatureItemId>6'),
            (b'<CharacteristicItemId>5', b'<CharacteristicItemId>4'),
            (b'<FeatureItemIds n="1"/>', b'<FeatureItemIds n="1"><Id>8</Id></FeatureItemIds>'),
            (b'<Id>10</Id>', b'<Id>10</Id><Id>10</Id>'),
        ]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                q.read_qif(fixture().replace(old, new))


def mini_archive(path, fault=None):
    with tarfile.open(path, "w:gz") as archive:
        def add(name, data=b""):
            member = tarfile.TarInfo("sample/tdp/mtc/" + name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))

        for component in ("Box", "Cover", "Plate"):
            add(f"FAIR/example {component}_Results.qif", fixture())
            add(f"QIF-IncomingInspection/{component}Results_2_samples.QIF", fixture())
            for i in range(1, 21):
                if fault == "missing" and component == "Cover" and i == 2:
                    continue
                add(f"MTConnect/{component}-Hurco05-{i:02}of20.xml")
        add("MTConnect/Devices.xml")
        add("PartData/Box-Hurco05-01of20.xml")
        if fault == "duplicate":
            add("MTConnect/Box-Hurco04-01of20.xml")
        if fault == "extra":
            add("FAIR/alternate Box_Results.qif", fixture())


class ArchiveTests(unittest.TestCase):
    def test_separate_documents_and_count_only_trace_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mini.tar.gz"
            mini_archive(path)
            docs, traces = q.read_archive(path)
            self.assertEqual(set(docs), {(c, s) for c in q.Component for s in q.Stage})
            self.assertEqual(traces[q.Component.BOX], set(range(1, 21)))
            self.assertIn("unverified", q.report(docs, traces))
            for fault in ("duplicate", "missing", "extra"):
                mini_archive(path, fault)
                with self.subTest(fault=fault), self.assertRaises(ValueError):
                    q.read_archive(path)

    @unittest.skipUnless(os.getenv("CHECK_9101") == "1", "set CHECK_9101=1 for the archive")
    def test_real_reference_chains(self):
        from scripts.corpus import verified_path

        docs, traces = q.read_archive(verified_path(9101))
        box = docs[q.Component.BOX, q.Stage.FAIR]
        audit = q.coverage(box, traces[q.Component.BOX], q.Stage.FAIR)
        self.assertEqual((audit.ordered[:4], audit.gaps), ((13, 7, 4, 9), {1}))
        plate = docs[q.Component.PLATE, q.Stage.FAIR]
        self.assertEqual((len(plate.components), len(plate.results), plate.orphans()),
                         (21, 20, set()))
        self.assertEqual((plate.results[0].id, plate.results[0].components), (117, (156, 157)))
        self.assertEqual((plate.components[156], plate.components[157]), ("1", None))
        self.assertEqual(q.coverage(plate, traces[q.Component.PLATE], q.Stage.FAIR).ambiguous, {1})
        incoming = docs[q.Component.BOX, q.Stage.INCOMING]
        self.assertIsNone(incoming.components[1529])
        self.assertEqual(incoming.results[-1].components, (1529,))
        first = incoming.results[0]
        counts = Counter(a.item for a in first.readings)
        self.assertEqual((first.id, first.components, len(first.readings), len(counts),
                          counts[62], counts[68]), (219, (4,), 47, 15, 8, 8))
        cover = docs[q.Component.COVER, q.Stage.INCOMING]
        self.assertEqual(cover.issues, (q.Issue(571, "FeatureItemIds", 1, 0),))
        self.assertEqual(sum(len(d.issues) for d in docs.values()), 1)
        result = next(r for r in cover.results if r.id == 612)
        actual = next(a for a in result.readings if a.id == 572)
        self.assertEqual((result.components, actual.item, actual.status,
                          actual.feature_actuals, result.features[565]),
                         ((558,), 571, "PASS", (565,), 19))
        expected = [(852, 3), (892, 1), (559, 1), (541, 0), (662, 98), (569, 51)]
        self.assertEqual([(d.statuses()["PASS"], d.statuses()["FAIL"])
                          for _, d in sorted(docs.items())], expected)
