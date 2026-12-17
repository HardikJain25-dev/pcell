from app.services.dataset_importer import preview_canonical_data


def test_preview_canonical_data():
    canonical_data = {
        "students": [
            {
                "roll_no": "TEST001",
                "name": "Private Student",
            }
        ],
        "companies": [
            {
                "name": "Test Company",
                "match_key": "test_company",
            }
        ],
        "courses": [
            {
                "name": "B.Sc. Computer Science",
            }
        ],
        "opportunities": [
            {
                "academic_year_id": 1,
                "opportunity_type": "Placement",
            }
        ],
    }

    preview = preview_canonical_data(canonical_data)

    assert preview.students == 1
    assert preview.companies == 1
    assert preview.courses == 1
    assert preview.opportunities == 1
    assert preview.errors == []