# 09 · What did the tool actually make?

An intended feature, a possible way to remove stock, an observed process and a measured characteristic answer four different questions. A teaching example requires a supported connection between them. The [ledger](../manifests/09_measurement.tsv) gives full revisions and hashes.

## A traceable example with real gaps

We acquired the [NIST Smart Manufacturing Systems Test Bed](https://github.com/usnistgov/smstestbed/tree/968279f14ebe96c03c8877eeb1901cf6b4c8fbab/tdp) (9101) at commit `968279f1`. Its two packages serve different purposes.

- `d2mi` has three CAD formats (PRT, SAT, STP) for part 827-9999-904, three native MCX-8 files, three NC files and nine setup documents. A test of design intent through setup is feasible. A measured surface for every tool engagement is absent.
- `mtc` has four CAD revision directories, native parts and assemblies, a neutral assembly file, setup/tool information for the plate, 26 NC files, raw and cleaned logs, an MTConnect 1.3 device file, streams and two sets of inspections in QIF 2.1. The revision is relevant even when the displayed part name stays the same. `PartData` and `MTConnect` each supply 20 instance traces per component. Their shared history precludes treating them as separate operations.

Counted the following directly from the six documents, by element local name under the QIF 2 namespace. Columns count result groups, serial elements and literal characteristic status elements. They do **not** count failed parts. “Incoming” means receiving inspection.

| Component | Inspection | MeasurementResults | SerialNumber | PASS | FAIL |
| --- | --- | ---: | ---: | ---: | ---: |
| Box | First article | 19 | 19 | 852 | 3 |
| Box | Incoming | 19 | 18 | 892 | 1 |
| Cover | First article | 20 | 20 | 559 | 1 |
| Cover | Incoming | 20 | 19 | 541 | 0 |
| Plate | First article | 20 | 20 | 662 | 98 |
| Plate | Incoming | 20 | 19 | 569 | 51 |

The box first-article serials begin 13, 7, 4 and 9 and omit 1. Relating the first trace to the first result would give a false training pair. The receiving reports encode their serials differently. A missing serial element is a reason to check document context and actual component references before joining. The plate first-article document contains 38 characteristic item references per measured component. The incoming report contains 31. The distinct denominators already rule out comparing raw failure totals as a process improvement.

[Hedberg et al.](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=928791) (9005, Table 3, §§4.1 and 5.1) report 18 box units, 20 covers and 20 plates, with 0, 1 and 51 failed tests respectively. The archive has multiple measurement stages and a different population in some files. We have not established the exact population or filtering rule behind every published count. Preserve the discrepancy. [Kwon et al.](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=929188) (9002, Table 1, Fig. 7) show why a tolerance in a STEP model needs a semantic mapping to the QIF characteristic and its definition. [Lifecycle graphs](https://doi.org/10.1115/1.4044921) (9004, Listing 2) keep an assembly occurrence distinct from a manufactured part. Obtain the actual cross-reference before using an outcome as supervision.

## One failing schema example

The NIST [QIF implementation](https://github.com/usnistgov/QIF/tree/aa40c93609c635b7e66a6459255c1b60f3508e50/xsd) (9103) includes 2.0 schemas. The records above declare 2.1.0. We obtained the [DMSC 2.1 archive](https://qifstandards.org/qif-2-1/) (9201) and used its offline schema unchanged. Five documents validated. At line 910 in `CoverResults_20_samples.QIF`, perpendicularity characteristic item 571 declares a list of one feature item ID and supplies none. libxml2 2.15.4 rejects the missing child. An empty association must never become the closest geometric feature by default. The table still records the literal statuses in that file. Their semantic use is unresolved.

Reproduce with the originals for 9101 and 9201 restored, the 9101 working tree extracted and `unzip` and `xmllint` installed. This command deliberately requests the failing record.

```sh
mkdir -p context/qif
unzip -p quarantine/09/QIF-2.1.zip QIF_2.1_XMLSchemaFiles.zip > context/qif/schema.zip
unzip -oq context/qif/schema.zip -d context/qif
xmllint --noout --nonet --schema context/qif/QIFApplications/QIFDocumentLocal.xsd \
  quarantine/src/9101/*/tdp/mtc/QIF-IncomingInspection/CoverResults_20_samples.QIF
```

## Implications for sensing and action

1. Preserve the intended region, revision, frame, units and tolerance semantics. Attach measurements to an instance and operation with an explicit transformation and validity interval. Never use a filename or order as the identity of the physical part.
2. Preserve distinct observations, reported setpoints and inferred state. [NISTIR 6556](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=823374) (9001, §§3.4, 3.5.7 and 4) requires modal state to interpret a trace. A canonical motion remains a request. One cannot infer actual stock or material removal from such a request.
3. For telemetry preserve channel definition, units, clock, observation time, sequence and availability. The [agent's circular buffer](https://github.com/mtconnect/cppagent/blob/016fe5924343abb704cf609064b5caa4e411b98e/src/mtconnect/buffer/circular_buffer.hpp#L34-L88) (9105) has a movable first sequence. In 9101 the first box trace includes a gap from 16:37 to 18:06 UTC before active production. Never fill such a gap with an assumed cut. See [manufacturing data recommendations](https://doi.org/10.6028/NIST.AMS.300-11) (9003, §§4.1–4.5).
4. Treat an inspection outcome as conditional on access, procedure, equipment, datum alignment and sampling. No export here supplies a complete observed surface after every intervention. This package can test a broken association, a coverage gap and disagreement between evidence sources. It cannot alone establish a causal map from an arbitrary action to a local surface change.

Other references include the [CAD PMI test matrix](https://github.com/usnistgov/CAD-PMI-Testing/tree/a8f6e24565ca59175203cd58af306d62ac454a5d) (9102) and the [STEP File Analyzer](https://github.com/usnistgov/SFA/tree/67d4a82ead56166f0e5a8de6dadafc1c2e5b9111) (9104). The former includes CSV definitions and test results. The latter includes source and packaged releases. Neither was executed or bundled as part of this project.
