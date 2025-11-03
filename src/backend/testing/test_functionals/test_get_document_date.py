import pytest
from sqlalchemy import create_engine, text
from datetime import datetime


@pytest.fixture(scope="module")
def db_engine():
    """
    Fixture to create a PostgreSQL engine for testing.
    Replace connection URL as needed.
    """
    engine = create_engine("postgresql+psycopg2://postgres:25b662b7-bf49-43b8-9815-edeac04e8eaf@6ocf7sbf.postgres.database.azure.com/combinedb")
    yield engine
    engine.dispose()

@pytest.fixture(scope="module", autouse=True)
def setup_function(db_engine):
    """Ensure get_document_date() exists before testing."""
    create_function_sql = """
    DROP FUNCTION IF EXISTS get_document_date(jsonb, timestamp);
    CREATE OR REPLACE FUNCTION get_document_date(meta jsonb, created_at timestamp)
    RETURNS date AS $$
    BEGIN
        RETURN COALESCE(
            TO_DATE(meta->>'date', 'DD-MM-YYYY'),
            DATE(created_at)
        );
    EXCEPTION WHEN OTHERS THEN
        RETURN DATE(created_at);
    END;
    $$ LANGUAGE plpgsql IMMUTABLE;
    """
    with db_engine.begin() as conn:
        conn.execute(text(create_function_sql))

@pytest.mark.parametrize(
    "meta_json, created_at, expected_date, case_name",
    [
        # ✅ Proper full date
        ('{"date": "10-05-2024"}', "2024-05-09 10:00:00", "2024-05-10", "✅ Valid full date (DD-MM-YYYY)"),

        # ⚠️ Invalid formats
        ('{"date": "2024/05/10"}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Invalid date format (slashes instead of dashes)"),
        ('{"date": "FY 25-26"}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Fiscal Year format (fallback expected)"),
        ('{"date": "FY-23-24"}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Fiscal Year short format (fallback expected)"),
        ('{"date": "10-2024"}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Missing day in date (fallback expected)"),
        ('{"date": "May-2024"}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Month-Year format (fallback expected)"),
        ('{"date": "2023"}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Year-only format (fallback expected)"),

        # ⚠️ Empty or null meta
        ('{}', "2024-05-09 10:00:00", "2024-05-09", "⚠️ Missing date key (fallback expected)"),
        (None, "2024-05-09 10:00:00", "2024-05-09", "⚠️ Null meta (fallback expected)"),

        # ✅ Edge-case: Correct date but with extra spaces
        ('{"date": "  01-01-2025  "}', "2024-05-09 10:00:00", "2025-01-01", "✅ Valid date with extra spaces (should parse correctly)"),
    ]
)



def test_get_document_date(db_engine, meta_json, created_at, expected_date, case_name, capsys):
    """Test PostgreSQL get_document_date() function for various input cases."""
    
    query = text("""
        SELECT TO_CHAR(
            get_document_date(
                CAST(:meta AS jsonb),
                CAST(:created_at AS timestamp)
            ),
            'YYYY-MM-DD'
        ) AS result;
    """)

    with db_engine.begin() as conn:
        result = conn.execute(
            query, {"meta": meta_json, "created_at": created_at}
        ).scalar()

    # ✅ Add print output for clarity in pytest
    print(f"\n--- {case_name} ---")
    print(f"Meta: {meta_json}")
    print(f"Created At: {created_at}")
    print(f"Result (from PostgreSQL): {result}")
    print(f"Expected: {expected_date}\n")

    assert result == expected_date, f"❌ {case_name}: Expected {expected_date}, got {result}"
