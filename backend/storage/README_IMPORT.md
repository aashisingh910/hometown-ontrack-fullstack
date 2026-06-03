# HomeTown Real Employee Import Bundle

This bundle maps real staff employees to real stores and real managers using numeric site codes.

Use these files:
- staff_users_import_clean.json: staff users mapped to store_id/store_code and manager_id.
- employee_store_mapping.json: direct staff-store-manager mapping table.
- staff_by_manager_store_mapping.json: manager-wise team grouping for validation.
- employee_profiles.json: original employee profiles.
- monthly_targets_may_2026.json: May monthly target by employee.
- daily_targets_may_2026.json: daily target records by employee.
- weekly_offs_may_2026.json: weekly off dates extracted from target sheet.
- imported_leaves_may_2026.json: leave records extracted from target sheet.
- manager_target_rows_review.json: manager rows excluded from staff import.
- employee_import_review_flags.json: duplicate/ambiguous rows to review.

Mapping rule:
employee.store_code == manager.store_code == store.store_code.

All geofence attendance should use store coordinates from stores.json and 200m radius.
