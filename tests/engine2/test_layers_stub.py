def _result(de_table, **provenance_overrides):
    provenance = {
        "input_path": "raw_counts",
        "reference_group": "WT",
        "test_group": "MUT",
        "contrast_label": "MUT_vs_WT",
        "sample_roles": {
            "s1": "reference",
            "s2": "reference",
            "s3": "test",
            "s4": "test",
            "s5": "excluded",
        },
        "filters_applied_by_us": ["low_count_drop"],
        "filters_unknown_upstream": [],
    }
    provenance.update(provenance_overrides)
    return {"de_table": de_table, "provenance": provenance}


def test_gene_above_threshold_survives_and_below_it_is_dropped(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": -6.58, "padj": 0.001},
            {"Geneid": "YAL002W", "log2FoldChange": 0.2, "padj": 0.9},
        ]
    )

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    genes = [row["Geneid"] for row in response.json()["rows"]]
    assert genes == ["YAL001C"]


def test_undefined_padj_gene_is_excluded_but_counted_separately(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": None},
            {"Geneid": "YAL002W", "log2FoldChange": 1.5, "padj": 0.9},
        ]
    )

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert [row["Geneid"] for row in body["rows"]] == []
    notes = body["layer_notes"]
    assert notes["not_testable_count"] == 1
    assert notes["tested_count"] == 1
    assert notes["passed_count"] == 0


def test_threshold_and_rationale_appear_in_layer_notes(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["padj_threshold"] == 0.05
    assert notes["log2fc_threshold"] == 1.0
    assert notes["rationale"]


def test_tested_not_testable_and_passed_counts_appear_in_output(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001},
            {"Geneid": "YAL002W", "log2FoldChange": 0.1, "padj": 0.9},
            {"Geneid": "YAL003C", "log2FoldChange": 1.5, "padj": None},
        ]
    )

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["tested_count"] == 2
    assert notes["not_testable_count"] == 1
    assert notes["passed_count"] == 1


def test_rows_are_ordered_by_fold_change_magnitude_with_direction_preserved(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": 0.01},
            {"Geneid": "YAL002W", "log2FoldChange": -6.58, "padj": 0.001},
            {"Geneid": "YAL003C", "log2FoldChange": 3.0, "padj": 0.02},
        ]
    )

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert [row["Geneid"] for row in rows] == ["YAL002W", "YAL003C", "YAL001C"]
    by_gene = {row["Geneid"]: row for row in rows}
    assert by_gene["YAL002W"]["direction"] == "down"
    assert by_gene["YAL003C"]["direction"] == "up"
    assert by_gene["YAL001C"]["direction"] == "up"


def test_each_row_carries_an_explicit_rank(client):
    payload = _result(
        [
            {"Geneid": "YAL001C", "log2FoldChange": 1.5, "padj": 0.01},
            {"Geneid": "YAL002W", "log2FoldChange": -6.58, "padj": 0.001},
        ]
    )

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    ranks = {row["Geneid"]: row["rank"] for row in rows}
    assert ranks["YAL002W"] == 1
    assert ranks["YAL001C"] == 2


def test_provenance_is_returned_unchanged_including_unknown_upstream_note(client):
    payload = _result(
        [{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}],
        input_path="precomputed",
        filters_applied_by_us=[],
        filters_unknown_upstream=["low_count_drop"],
    )

    response = client.post("/layers", json=payload)

    assert response.json()["provenance"] == payload["provenance"]


def test_empty_result_when_nothing_passes_states_counts_and_threshold(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 0.2, "padj": 0.9}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["rows"] == []
    notes = body["layer_notes"]
    assert notes["tested_count"] == 1
    assert notes["passed_count"] == 0
    assert notes["padj_threshold"] == 0.05


def test_refseq_accession_is_translated_to_name_and_description(client):
    payload = _result([{"Geneid": "NM_000001.1", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["systematic_name"] == "YAL001C"
    assert row["common_name"] == "TFC3"
    assert row["description"] == "Test gene one description"
    assert row["resolution"] == "accession"


def test_accession_translation_ignores_version_suffix(client):
    payload = _result([{"Geneid": "NM_000002.9", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["systematic_name"] == "YAL002W"
    assert row["common_name"] is None
    assert row["resolution"] == "accession"


def test_systematic_name_geneid_passes_through_with_resolution_recorded(client):
    payload = _result([{"Geneid": "YAL003C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["systematic_name"] == "YAL003C"
    assert row["common_name"] == "EFB1"
    assert row["resolution"] == "systematic_name"


def test_unresolved_identifier_stays_in_table_unannotated(client):
    payload = _result([{"Geneid": "NOT_A_REAL_ID", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["resolution"] == "unresolved"
    assert row["systematic_name"] is None
    assert row["common_name"] is None
    assert row["description"] is None


def test_shared_mitochondrial_accession_does_not_inflate_row_count(client):
    payload = _result(
        [
            {"Geneid": "NC_001224.1", "log2FoldChange": 2.0, "padj": 0.001},
            {"Geneid": "YAL001C", "log2FoldChange": 3.0, "padj": 0.001},
        ]
    )

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert len(rows) == 2
    mito_row = next(row for row in rows if row["Geneid"] == "NC_001224.1")
    assert mito_row["resolution"] == "accession"
    assert mito_row["systematic_name"] in {"Q0045", "Q0080", "Q0250"}


def test_resolved_gene_carries_its_locus(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    locus = response.json()["rows"][0]["locus"]
    assert locus == {
        "chromosome": "I",
        "start": 100,
        "end": 200,
        "strand": "-",
    }


def test_forward_strand_gene_carries_a_plus_strand_locus(client):
    payload = _result([{"Geneid": "YAL002W", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    assert response.json()["rows"][0]["locus"]["strand"] == "+"


def test_unresolved_gene_carries_no_locus(client):
    payload = _result([{"Geneid": "NOT_A_REAL_ID", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["resolution"] == "unresolved"
    assert row["locus"] is None


def test_resolved_gene_without_coordinates_is_not_read_as_unresolved(client):
    payload = _result([{"Geneid": "YAL004W", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["resolution"] == "systematic_name"
    assert row["systematic_name"] == "YAL004W"
    assert row["locus"] is None


def test_shared_mitochondrial_accession_carries_one_locus_not_several(client):
    payload = _result([{"Geneid": "NC_001224.1", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    rows = response.json()["rows"]
    assert len(rows) == 1
    assert rows[0]["locus"] == {
        "chromosome": "Mito",
        "start": 1,
        "end": 100,
        "strand": "+",
    }


def test_layer_notes_restate_the_comparison_and_what_direction_means(client):
    payload = _result(
        [{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}],
        reference_group="WT",
        test_group="MUT",
    )

    response = client.post("/layers", json=payload)

    note = response.json()["layer_notes"]["comparison_note"]
    assert note == (
        "Test: MUT, Reference: WT — positive log2FoldChange means higher "
        "in MUT, negative means higher in WT."
    )


def test_missing_reference_file_fails_loudly_naming_the_file(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_R64_PATH", "/nonexistent/R64.csv")
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/nonexistent/R64.csv" in detail
    assert "local-only" in detail


def test_de_table_row_requires_log2fc_and_geneid(client):
    payload = _result([{"Geneid": "YAL001C"}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 422


def test_sample_role_must_be_one_of_the_three_canonical_states(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 1.0, "padj": 0.01}])
    payload["provenance"]["sample_roles"]["s1"] = "control"

    response = client.post("/layers", json=payload)

    assert response.status_code == 422


def test_go_match_names_the_specific_term_and_its_id(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == [
        {"name": "Ethanol metabolic process", "go_id": "GO:0006067", "caveat": None}
    ]


def test_osmotic_stress_match_carries_its_caveat(client):
    payload = _result([{"Geneid": "YAL002W", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert len(row["go_matches"]) == 1
    match = row["go_matches"][0]
    assert match["go_id"] == "GO:0006970"
    assert match["caveat"]
    assert "salt" in match["caveat"] and "sugar" in match["caveat"]


def test_negating_gaf_qualifier_is_not_counted_as_a_match(client):
    payload = _result([{"Geneid": "YAL003C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == []


def test_unmatched_gene_is_expressed_as_no_match_not_irrelevant(client):
    payload = _result([{"Geneid": "Q0045", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == []
    assert row["go_match_note"] == "no match among the terms checked"


def test_gene_with_go_match_carries_no_absence_note(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_match_note"] is None


def test_duplicate_evidence_for_the_same_go_term_counts_as_one_match(client):
    # The fixture GAF carries two rows for YAL001C's GO:0006067 (two
    # evidence codes) - the gene must not be credited with the match twice.
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["go_matches"] == [
        {"name": "Ethanol metabolic process", "go_id": "GO:0006067", "caveat": None}
    ]


def test_gaf_row_with_an_ambiguous_synonym_list_is_not_joined(client):
    # The fixture GAF carries a row (S000000099) whose synonym list has two
    # systematic-name-shaped entries, including YAL002W - a former
    # systematic name retained as an alias. It must not be indexed under
    # YAL002W, or that gene's real GO matches would be contaminated by an
    # unrelated gene's annotation.
    payload = _result([{"Geneid": "YAL002W", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert len(row["go_matches"]) == 1
    match = row["go_matches"][0]
    assert match["go_id"] == "GO:0006970"
    assert "salt" in match["caveat"] and "sugar" in match["caveat"]


def test_layer_notes_state_how_many_gaf_rows_were_unindexable(client):
    # The fixture GAF carries one row (S000000099) whose synonym list is
    # ambiguous. Skipping it is right, but a skipped row costs a gene
    # annotations it really has, so the count is stated rather than
    # silently absorbed into "no match among the terms checked".
    payload = _result([{"Geneid": "YAL002W", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    note = response.json()["layer_notes"]["go_unindexable_note"]
    assert note.startswith("1 GAF rows were not indexed")
    assert "unambiguous systematic name" in note


def test_layer_notes_list_all_terms_checked_with_go_ids(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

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
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    scope_note = response.json()["layer_notes"]["go_scope_note"]
    assert "narrow" in scope_note
    assert "pretreatment" in scope_note
    assert "pentose" in scope_note or "xylose" in scope_note


def test_missing_gaf_file_fails_loudly_naming_the_file(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_GAF_PATH", "/nonexistent/sgd.gaf")
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/nonexistent/sgd.gaf" in detail
    assert "local-only" in detail


def test_catalog_hit_carries_all_its_fields_verbatim(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    hit = response.json()["rows"][0]["catalog_hit"]
    assert hit == {
        "intervention": "overexpression",
        "quantified_effect": "+9.58% ethanol conc. vs control at 43C",
        "condition": "heat stress",
        "source": "Test et al. 2025 Test Journal 1:1",
        "doi": "10.1000/test.primary",
        "status": "primary",
    }


def test_catalog_hit_status_distinguishes_primary_from_secondary(client):
    payload = _result([{"Geneid": "YAL002W", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    hit = response.json()["rows"][0]["catalog_hit"]
    assert hit["status"] == "secondary"


def test_gene_absent_from_catalog_has_no_hit(client):
    payload = _result([{"Geneid": "YAL003C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["catalog_hit"] is None
    assert row["catalog_note"] == "absent from the verified catalogue (2-entry list)"


def test_gene_with_catalog_hit_carries_no_absence_note(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    row = response.json()["rows"][0]
    assert row["catalog_note"] is None


def test_layer_notes_state_catalog_size_and_inclusion_bar(client):
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    notes = response.json()["layer_notes"]
    assert notes["catalog_size"] == 2
    assert "published experiment" in notes["catalog_inclusion_bar"]
    assert "measured" in notes["catalog_inclusion_bar"]


def test_missing_catalog_file_fails_loudly_naming_the_file(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", "/nonexistent/catalog.csv")
    payload = _result([{"Geneid": "YAL001C", "log2FoldChange": 2.0, "padj": 0.001}])

    response = client.post("/layers", json=payload)

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "/nonexistent/catalog.csv" in detail
    assert "local-only" in detail
