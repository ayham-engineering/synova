"""Engine 2's layers (significance, gene names, loci, GO terms, catalogue), over HTTP.

Every row posted here is a real DESeq2 result for a real yeast gene, and every
reference lookup reads a real subset of R64, the SGD gene association file or
the team's literature catalogue. Where real data lacks a case a test needs, the
test uses a fixture that is real data with one named defect, says so, and
the defect is recorded in tests/engine2/fixtures/PROVENANCE.json. Sources and
licences are in that file and in tests/engine2/real_fixtures.py: counts from
Schurch et al. (2016), doi:10.1261/rna.053959.115 (MIT repository, CC BY 4.0
article); R64 from Ensembl; GO annotations CC BY 4.0.
"""

from tests.engine2.real_fixtures import (
    ADE1,
    ADH1,
    DDR2,
    DEFECT_CATALOGUE_SECONDARY_STATUS,
    DEFECT_GAF_ALIAS_COLLISION,
    DEFECT_GAF_NOT_QUALIFIER,
    DEFECT_R64_BLANK_COORDINATES,
    HSP12,
    MITO_NA,
    PDC6,
    SHARED_MITO_ACCESSION,
    SNF2,
    UNNAMED,
    UNRESOLVED,
    accession_of,
    catalogue_row,
    catalogue_rows,
    de_row,
    gaf_rows_without_one_systematic_name,
    genes_sharing_accession,
    layers_payload as _result,
    r64_row,
    r64_rows,
    with_identifier,
)


def test_gene_above_threshold_survives_and_below_it_is_dropped(client):
    # SNF2 falls by log2FC -7.6 (significant); ADH1 barely moves (log2FC -0.25, padj 0.46).
    payload = _result([de_row(SNF2), de_row(ADH1)])

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    genes = [row["Geneid"] for row in response.json()["rows"]]
    assert genes == [SNF2]


def test_undefined_padj_gene_is_excluded_but_counted_separately(client):
    # Q0060 is a real DESeq2 row with log2FC -1.6 and an undefined adjusted p-value.
    payload = _result([de_row(MITO_NA), de_row(ADH1)])

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert [row["Geneid"] for row in body["rows"]] == []
    notes = body["layer_notes"]
    assert notes["not_testable_count"] == 1
    assert notes["tested_count"] == 1
    assert notes["passed_count"] == 0


def test_threshold_and_rationale_appear_in_layer_notes(client):
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["padj_threshold"] == 0.05
    assert notes["log2fc_threshold"] == 1.0
    assert notes["rationale"]


def test_tested_not_testable_and_passed_counts_appear_in_output(client):
    payload = _result([de_row(SNF2), de_row(ADH1), de_row(MITO_NA)])

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["tested_count"] == 2
    assert notes["not_testable_count"] == 1
    assert notes["passed_count"] == 1


def test_rows_are_ordered_by_fold_change_magnitude_with_direction_preserved(client):
    # log2FC: UNNAMED +1.26, SNF2 -7.58, PDC6 +2.89, all real and all significant.
    payload = _result([de_row(UNNAMED), de_row(SNF2), de_row(PDC6)])

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert [row["Geneid"] for row in rows] == [SNF2, PDC6, UNNAMED]
    by_gene = {row["Geneid"]: row for row in rows}
    assert by_gene[SNF2]["direction"] == "down"
    assert by_gene[PDC6]["direction"] == "up"
    assert by_gene[UNNAMED]["direction"] == "up"


def test_each_row_carries_an_explicit_rank(client):
    payload = _result([de_row(UNNAMED), de_row(SNF2)])

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    ranks = {row["Geneid"]: row["rank"] for row in rows}
    assert ranks[SNF2] == 1
    assert ranks[UNNAMED] == 2


def test_provenance_is_returned_unchanged_including_unknown_upstream_note(client):
    payload = _result(
        [de_row(SNF2)],
        input_path="precomputed",
        filters_applied_by_us=[],
        filters_unknown_upstream=["low_count_drop"],
    )

    response = client.post("/layers", json=payload)

    assert response.json()["provenance"] == payload["provenance"]


def test_empty_result_when_nothing_passes_states_counts_and_threshold(client):
    payload = _result([de_row(ADH1)])

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["rows"] == []
    notes = body["layer_notes"]
    assert notes["tested_count"] == 1
    assert notes["passed_count"] == 0
    assert notes["padj_threshold"] == 0.05


def test_refseq_accession_is_translated_to_name_and_description(client):
    # The real SNF2 row, keyed by SNF2's real RefSeq accession, as some pipelines write it.
    payload = _result([with_identifier(de_row(SNF2), accession_of(SNF2))])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["systematic_name"] == SNF2
    assert row["common_name"] == "SNF2"
    assert row["description"] == r64_row(SNF2)["Gene description"]
    assert row["description"].startswith("Catalytic subunit of the SWI/SNF chromatin remodeling complex")
    assert row["resolution"] == "accession"


def test_accession_translation_ignores_version_suffix(client):
    # Defect: the real accession of the unnamed gene with its version number changed (.1 to .9).
    changed_version = accession_of(UNNAMED).rsplit(".", 1)[0] + ".9"
    assert changed_version != accession_of(UNNAMED)
    payload = _result([with_identifier(de_row(UNNAMED), changed_version)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["systematic_name"] == UNNAMED
    assert row["common_name"] is None
    assert row["resolution"] == "accession"


def test_systematic_name_geneid_passes_through_with_resolution_recorded(client):
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["systematic_name"] == SNF2
    assert row["common_name"] == "SNF2"
    assert row["resolution"] == "systematic_name"


def test_unresolved_identifier_stays_in_table_unannotated(client):
    # 21S_rRNA is a real, significant row whose identifier is absent from R64.
    payload = _result([de_row(UNRESOLVED)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["resolution"] == "unresolved"
    assert row["systematic_name"] is None
    assert row["common_name"] is None
    assert row["description"] is None


def test_shared_mitochondrial_accession_does_not_inflate_row_count(client):
    # Defect: the real 21S rRNA row (an mtDNA-encoded gene) keyed by the mitochondrial accession that
    # several real genes share. No real mitochondrial gene is significant in this data.
    payload = _result(
        [with_identifier(de_row(UNRESOLVED), SHARED_MITO_ACCESSION), de_row(UNNAMED)]
    )

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert len(rows) == 2
    mito_row = next(row for row in rows if row["Geneid"] == SHARED_MITO_ACCESSION)
    assert mito_row["resolution"] == "accession"
    assert mito_row["systematic_name"] in set(genes_sharing_accession(SHARED_MITO_ACCESSION))
    assert len(genes_sharing_accession(SHARED_MITO_ACCESSION)) > 1


def test_resolved_gene_carries_its_locus(client):
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    locus = response.json()["rows"][0]["locus"]
    assert locus == {
        "chromosome": "XV",
        "start": 855147,
        "end": 860258,
        "strand": "-",
    }


def test_forward_strand_gene_carries_a_plus_strand_locus(client):
    payload = _result([de_row(UNNAMED)])

    response = client.post("/layers", json=payload)

    assert response.json()["rows"][0]["locus"]["strand"] == "+"


def test_unresolved_gene_carries_no_locus(client):
    payload = _result([de_row(UNRESOLVED)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["resolution"] == "unresolved"
    assert row["locus"] is None


def test_resolved_gene_without_coordinates_is_not_read_as_unresolved(client, monkeypatch):
    # Defect: the real R64 row for ADE1 with its chromosome, start, end and strand emptied.
    monkeypatch.setenv("ENGINE2_R64_PATH", str(DEFECT_R64_BLANK_COORDINATES))
    payload = _result([de_row(ADE1)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["resolution"] == "systematic_name"
    assert row["systematic_name"] == ADE1
    assert row["locus"] is None


def test_shared_mitochondrial_accession_carries_one_locus_not_several(client):
    payload = _result([with_identifier(de_row(UNRESOLVED), SHARED_MITO_ACCESSION)])

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert len(rows) == 1
    # The first real R64 row that carries the shared accession supplies the one locus.
    first = next(r for r in r64_rows() if r["RefSeq DNA ID"] == SHARED_MITO_ACCESSION)
    assert first["Chromosome/scaffold name"] == "Mito"
    assert rows[0]["locus"] == {
        "chromosome": "Mito",
        "start": int(first["Gene start (bp)"]),
        "end": int(first["Gene end (bp)"]),
        "strand": "+",
    }


def test_layer_notes_restate_the_comparison_and_what_direction_means(client):
    payload = _result(
        [de_row(SNF2)],
        reference_group="WT",
        test_group="Snf2",
    )

    response = client.post("/layers", json=payload)

    note = response.json()["layer_notes"]["comparison_note"]
    assert note == (
        "Test: Snf2, Reference: WT — positive log2FoldChange means higher "
        "in Snf2, negative means higher in WT."
    )


def test_missing_reference_file_fails_loudly_naming_the_file(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_R64_PATH", "/nonexistent/R64.csv")
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/nonexistent/R64.csv" in detail
    assert "local-only" in detail


def test_de_table_row_requires_log2fc_and_geneid(client):
    payload = _result([{"Geneid": SNF2}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 422


def test_sample_role_must_be_one_of_the_three_canonical_states(client):
    payload = _result([de_row(SNF2)])
    payload["provenance"]["sample_roles"]["WT_rep01"] = "control"

    response = client.post("/layers", json=payload)

    assert response.status_code == 422


def test_go_match_names_the_specific_term_and_its_id(client):
    # PDC6 is annotated to GO:0006067, ethanol metabolic process.
    payload = _result([de_row(PDC6)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == [
        {"name": "Ethanol metabolic process", "go_id": "GO:0006067", "caveat": None}
    ]


def test_osmotic_stress_match_carries_its_caveat(client):
    # HSP12 is annotated to GO:0006970, response to osmotic stress.
    payload = _result([de_row(HSP12)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert len(row["go_matches"]) == 1
    match = row["go_matches"][0]
    assert match["go_id"] == "GO:0006970"
    assert match["caveat"]
    assert "salt" in match["caveat"] and "sugar" in match["caveat"]


def test_negating_gaf_qualifier_is_not_counted_as_a_match(client, monkeypatch):
    # Defect: HSP12's real osmotic-stress annotation with its qualifier changed to NOT. The real file has
    # no NOT-qualified annotation of any of the six checked terms.
    monkeypatch.setenv("ENGINE2_GAF_PATH", str(DEFECT_GAF_NOT_QUALIFIER))
    payload = _result([de_row(HSP12)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == []


def test_unmatched_gene_is_expressed_as_no_match_not_irrelevant(client):
    # ADE1 is significant and has none of the six checked terms.
    payload = _result([de_row(ADE1)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == []
    assert row["go_match_note"] == "no match among the terms checked"


def test_gene_with_go_match_carries_no_absence_note(client):
    payload = _result([de_row(PDC6)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_match_note"] is None


def test_duplicate_evidence_for_the_same_go_term_counts_as_one_match(client):
    # The real GAF carries two rows for PDC6's GO:0006067 (two pieces of evidence) - the gene
    # must not be credited with the match twice.
    payload = _result([de_row(PDC6)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == [
        {"name": "Ethanol metabolic process", "go_id": "GO:0006067", "caveat": None}
    ]


def test_gaf_row_with_an_ambiguous_synonym_list_is_not_joined(client, monkeypatch):
    # DDR2 is YOL052C-A and its real GAF rows list a second systematic name (YOL053C-A). Defect: one of
    # those real rows has its GO term replaced by GO:0006970, so that if the row were wrongly indexed it
    # would credit DDR2 with a checked term. It must be skipped, because joining on the wrong name
    # silently mismatches a gene.
    monkeypatch.setenv("ENGINE2_GAF_PATH", str(DEFECT_GAF_ALIAS_COLLISION))
    payload = _result([de_row(DDR2)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == []


def test_layer_notes_state_how_many_gaf_rows_were_unindexable(client):
    # The real GAF subset carries every real row for DDR2, whose synonym list is ambiguous. Skipping
    # them is right, but a skipped row costs a gene annotations it really has, so the count is stated
    # rather than silently absorbed into "no match among the terms checked".
    expected = gaf_rows_without_one_systematic_name()
    assert expected > 0
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    note = response.json()["layer_notes"]["go_unindexable_note"]
    assert note.startswith(f"{expected} GAF rows were not indexed")
    assert "unambiguous systematic name" in note


def test_layer_notes_list_all_terms_checked_with_go_ids(client):
    payload = _result([de_row(PDC6)])

    response = client.post("/layers", json=payload)

    terms = response.json()["layer_notes"]["go_terms_checked"]
    assert {"name": "Ethanol metabolic process", "go_id": "GO:0006067", "caveat": None} in terms
    assert {
        "name": "Response to osmotic stress",
        "go_id": "GO:0006970",
        "caveat": None,
    } not in terms
    osmotic = next(t for t in terms if t["go_id"] == "GO:0006970")
    assert osmotic["caveat"]
    assert len(terms) == 6


def test_layer_notes_state_the_list_is_narrow_and_why(client):
    payload = _result([de_row(PDC6)])

    response = client.post("/layers", json=payload)

    scope_note = response.json()["layer_notes"]["go_scope_note"]
    assert "narrow" in scope_note
    assert "pretreatment" in scope_note
    assert "pentose" in scope_note or "xylose" in scope_note


def test_missing_gaf_file_fails_loudly_naming_the_file(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_GAF_PATH", "/nonexistent/sgd.gaf")
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/nonexistent/sgd.gaf" in detail
    assert "local-only" in detail


def test_catalog_hit_carries_all_its_fields_verbatim(client):
    # The unnamed gene's real catalogue entry: a knockout reported in Wang et al. 2022.
    payload = _result([de_row(UNNAMED)])

    response = client.post("/layers", json=payload)

    hit = response.json()["rows"][0]["catalog_hit"]
    entry = catalogue_row(UNNAMED)
    assert hit == {
        "intervention": entry["intervention"],
        "quantified_effect": entry["quantified_effect"],
        "condition": entry["stress_context"],
        "source": entry["source_paper"],
        "doi": entry["doi"],
        "status": "primary",
    }
    assert hit["intervention"] == "knockout"
    assert hit["doi"] == "10.1186/s13068-022-02109-x"
    assert hit["source"].startswith("Wang et al. 2022")


def test_catalog_hit_status_distinguishes_primary_from_secondary(client, monkeypatch):
    payload = _result([de_row(UNNAMED)])

    assert client.post("/layers", json=payload).json()["rows"][0]["catalog_hit"]["status"] == "primary"

    # Defect: the unnamed gene's entry with its source type replaced by a real secondary-entry text from
    # the same catalogue, because no gene with a secondary entry is significant in this data.
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", str(DEFECT_CATALOGUE_SECONDARY_STATUS))
    hit = client.post("/layers", json=payload).json()["rows"][0]["catalog_hit"]
    assert hit["status"] == "secondary"


def test_gene_absent_from_catalog_has_no_hit(client):
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["catalog_hit"] is None
    assert row["catalog_note"] == (
        f"absent from the literature catalogue ({len(catalogue_rows())}-entry list)"
    )


def test_gene_with_catalog_hit_carries_no_absence_note(client):
    payload = _result([de_row(UNNAMED)])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["catalog_note"] is None


def test_layer_notes_state_catalog_size_and_inclusion_bar(client):
    payload = _result([de_row(UNNAMED)])

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["catalog_size"] == len(catalogue_rows())
    assert "published experiment" in notes["catalog_inclusion_bar"]
    assert "measured" in notes["catalog_inclusion_bar"]


def test_missing_catalog_file_fails_loudly_naming_the_file(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", "/nonexistent/catalog.csv")
    payload = _result([de_row(SNF2)])

    response = client.post("/layers", json=payload)

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/nonexistent/catalog.csv" in detail
    assert "local-only" in detail
