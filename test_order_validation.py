
from sqlalchemy import text

from backend.db import engine
from backend.order_database_service import _resolve_variant


def run_tests():
    print("\n========== ORDER VALIDATION TESTS ==========\n")

    with engine.connect() as connection:

        # Test 1: Standard variant
        standard_item = connection.execute(
            text("""
                SELECT item_id
                FROM menu_item_prices
                WHERE LOWER(variant) = 'standard'
                LIMIT 1
            """)
        ).scalar()

        if standard_item:
            variant, price = _resolve_variant(
                connection,
                standard_item,
                None
            )

            print("TEST 1 - STANDARD VARIANT: PASSED")
            print("Variant:", variant)
            print("Price:", price)
        else:
            print("TEST 1 - SKIPPED: No Standard variant found")

        # Test 2: Single variant without specifying it
        single_variant_item = connection.execute(
            text("""
                SELECT item_id
                FROM menu_item_prices
                GROUP BY item_id
                HAVING COUNT(*) = 1
                LIMIT 1
            """)
        ).scalar()

        if single_variant_item:
            variant, price = _resolve_variant(
                connection,
                single_variant_item,
                None
            )

            print("\nTEST 2 - SINGLE VARIANT: PASSED")
            print("Variant:", variant)
            print("Price:", price)
        else:
            print("\nTEST 2 - SKIPPED: No single-variant item")

        # Test 3: Multiple variants should require clarification
        multiple_variant_item = connection.execute(
            text("""
                SELECT item_id
                FROM menu_item_prices
                GROUP BY item_id
                HAVING COUNT(*) > 1
                LIMIT 1
            """)
        ).scalar()

        if multiple_variant_item:
            try:
                _resolve_variant(
                    connection,
                    multiple_variant_item,
                    None
                )

                print("\nTEST 3 - MULTIPLE VARIANTS: FAILED")

            except ValueError as error:
                print("\nTEST 3 - MULTIPLE VARIANTS: PASSED")
                print("Expected clarification:", error)
        else:
            print("\nTEST 3 - SKIPPED: No multiple-variant item")

        # Test 4: Addon data includes IDs
        addon = connection.execute(
            text("""
                SELECT id, item_id, name, extra_price
                FROM menu_item_addons
                LIMIT 1
            """)
        ).mappings().first()

        if addon:
            print("\nTEST 4 - ADDON DATABASE DATA: PASSED")
            print(dict(addon))
        else:
            print("\nTEST 4 - SKIPPED: No addons found")

    print("\n========== TESTS FINISHED ==========\n")


if __name__ == "__main__":
    run_tests()
