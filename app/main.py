from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.request_logging import RequestLoggingMiddleware
from fastapi.openapi.utils import get_openapi

import app.models  # noqa: F401 — register all models with Base.metadata
import app.models.finance  # noqa: F401 — register finance models
from app.api.v1.api import api_router
from app.api.public_v1 import router as public_api_router
from app.core.config import APP_VERSION, CORS_ORIGINS, ENABLE_DEMO_SEED, INTERNAL_RELEASE, RELEASE_CANDIDATE, UPLOAD_DIR
from app.core.openapi import fix_ref_siblings
from app.db.base import Base
from app.db.project_template_seed import (
    ensure_project_types_and_templates,
    validate_project_template_health,
)
from app.db.engineering_stream_seed import ensure_engineering_streams
from app.db.phase7_schema_sync import ensure_phase7_foundation
from app.db.phase8_schema_sync import ensure_phase8_foundation
from app.db.phase9_schema_sync import ensure_phase9_foundation
from app.db.phase10_milestone_schema_sync import ensure_phase10_milestone_foundation
from app.db.phase11_email_schema_sync import ensure_email_foundation
from app.db.phase12_email_communication_schema_sync import ensure_email_communication_foundation
from app.db.phase13_multi_team_schema_sync import ensure_phase13_multi_team_foundation
from app.db.phase14_kpi_schema_sync import ensure_phase14_kpi_foundation
from app.db.phase15_working_model_schema_sync import ensure_phase15_working_model_foundation
from app.db.phase16_timesheet_contribution_schema_sync import ensure_phase16_timesheet_contribution_foundation
from app.db.phase17_ebmp_finance_schema_sync import ensure_phase17_ebmp_finance_foundation
from app.db.phase18_finance_annual_plan_schema_sync import (
    ensure_phase18_finance_annual_plan_foundation,
)
from app.db.phase19_timesheet_report_inclusion_schema_sync import (
    ensure_phase19_timesheet_report_inclusion_foundation,
)
from app.db.phase20_project_complexity_schema_sync import ensure_project_complexity
from app.db.phase21_project_workorder_schema_sync import ensure_project_workorder_metadata
from app.db.phase22_finance_rebuild_schema_sync import ensure_phase22_finance_rebuild_foundation
from app.db.phase23_finance_team_scope_schema_sync import (
    ensure_phase23_finance_team_scope_foundation,
)
from app.db.phase24_user_requires_salary_schema_sync import (
    ensure_phase24_user_requires_salary_foundation,
)
from app.db.phase25_expense_purchase_date_schema_sync import (
    ensure_phase25_expense_purchase_date_foundation,
)
from app.db.phase26_customer_currency_schema_sync import (
    ensure_phase26_customer_currency_foundation,
)
from app.db.phase27_fx_rate_backfill import ensure_phase27_fx_rate_backfill
from app.db.phase28_team_member_billable_schema_sync import (
    ensure_phase28_team_member_billable_foundation,
)
from app.db.phase29_quote_team_schema_sync import ensure_phase29_quote_team_foundation
from app.db.phase30_quote_external_number_schema_sync import (
    ensure_phase30_quote_external_number_foundation,
)
from app.db.phase31_overhead_role_billable_backfill import (
    ensure_phase31_overhead_role_billable_backfill,
)
from app.db.phase32_finance_quarterly_fee_bands_schema_sync import (
    ensure_phase32_finance_quarterly_fee_bands_foundation,
)
from app.db.phase33_management_team_schema_sync import (
    ensure_phase33_management_team_foundation,
)
from app.db.phase34_quote_quoted_date_schema_sync import (
    ensure_phase34_quote_quoted_date_foundation,
)
from app.db.phase35_overhead_team_merge_schema_sync import (
    ensure_phase35_overhead_team_merge_foundation,
)
from app.db.phase36_team_membership_periods_schema_sync import (
    ensure_phase36_team_membership_periods_foundation,
)
from app.db.phase37_performance_reviews_schema_sync import (
    ensure_phase37_performance_reviews_foundation,
)
from app.db.phase38_performance_review_enhancements_schema_sync import (
    ensure_phase38_performance_review_enhancements,
)
from app.db.phase39_performance_review_projects_schema_sync import (
    ensure_phase39_performance_review_projects_foundation,
)
from app.db.phase40_performance_review_form_schema_sync import (
    ensure_phase40_performance_review_form_foundation,
)
from app.db.phase41_performance_review_experience_schema_sync import (
    ensure_phase41_performance_review_experience_foundation,
)
from app.db.phase42_performance_skill_matrix_schema_sync import (
    ensure_phase42_performance_skill_matrix_foundation,
)
from app.db.phase43_quote_invoiced_date_schema_sync import (
    ensure_phase43_quote_invoiced_date_foundation,
)
from app.db.phase44_quote_invoicing_schema_sync import (
    ensure_phase44_quote_invoicing_foundation,
)
from app.db.phase45_performance_review_engine_schema_sync import (
    ensure_phase45_performance_review_engine_foundation,
)
from app.db.phase46_org_department_schema_sync import (
    ensure_phase46_org_department_foundation,
)
from app.db.phase47_user_lifecycle_schema_sync import (
    ensure_phase47_user_lifecycle_foundation,
)
from app.db.phase48_compensation_change_schema_sync import (
    ensure_phase48_compensation_change_foundation,
)
from app.db.phase49_role_hierarchy_schema_sync import (
    ensure_phase49_role_hierarchy_foundation,
)
from app.db.phase50_security_foundation_schema_sync import (
    ensure_phase50_security_foundation,
)
from app.db.phase51_department_standardization_schema_sync import (
    ensure_phase51_department_standardization,
)
from app.db.phase52_ticketing_schema_sync import (
    ensure_phase52_ticketing_foundation,
)
from app.db.phase53_ticket_routing_schema_sync import (
    ensure_phase53_ticket_routing_foundation,
)
from app.db.phase54_onboarding_schema_sync import (
    ensure_phase54_onboarding_foundation,
)
from app.db.phase55_exit_process_schema_sync import (
    ensure_phase55_exit_process_foundation,
)
from app.db.phase56_hr_process_control_schema_sync import (
    ensure_phase56_hr_process_control_foundation,
)
from app.db.phase57_background_jobs_schema_sync import (
    ensure_phase57_background_jobs_foundation,
)
from app.db.phase58_r3_portfolio_schema_sync import (
    ensure_phase58_r3_portfolio_foundation,
)
from app.db.phase59_r4_enterprise_schema_sync import (
    ensure_phase59_r4_enterprise_foundation,
)
from app.db.phase60_quote_payment_schema_sync import (
    ensure_phase60_quote_payment_foundation,
)
from app.db.phase61_quote_partial_payments_schema_sync import (
    ensure_phase61_quote_partial_payments_foundation,
)
from app.db.phase62_employee_training_schema_sync import (
    ensure_phase62_employee_training_foundation,
)
from app.db.phase63_corporate_tax_schema_sync import (
    ensure_phase63_corporate_tax_foundation,
)
from app.db.phase64_finance_planning_scenarios_schema_sync import (
    ensure_phase64_finance_planning_scenarios_foundation,
)
from app.db.phase65_hr_form_publish_schema_sync import (
    ensure_phase65_hr_form_publish_foundation,
)
from app.db.phase66_stream_numbering_schema_sync import (
    ensure_phase66_stream_numbering_foundation,
)
from app.db.phase67_employee_offboard_schema_sync import (
    ensure_phase67_employee_offboard_foundation,
)
from app.db.phase68_exit_interview_assessment_schema_sync import (
    ensure_phase68_exit_interview_assessment_foundation,
)
from app.db.phase69_commercial_tenancy_schema_sync import (
    ensure_phase69_commercial_tenancy_foundation,
)
from app.db.phase70_tenant_id_schema_sync import ensure_phase70_tenant_id_foundation
from app.db.phase71_tenant_unique_schema_sync import (
    ensure_phase71_tenant_unique_foundation,
)
from app.db.phase72_public_api_webhooks_schema_sync import (
    ensure_phase72_public_api_webhooks_foundation,
)
from app.db.phase73_webhook_retry_schema_sync import ensure_phase73_webhook_retry_foundation
from app.db.phase74_pg_rls_schema_sync import ensure_phase74_pg_rls_foundation
from app.db.phase75_commercial_readiness_schema_sync import (
    ensure_phase75_commercial_readiness_foundation,
)
from app.db.phase76_stream_platform_schema_sync import (
    ensure_phase76_stream_platform_foundation,
)
from app.db.phase77_command_center_schema_sync import (
    ensure_phase77_command_center_foundation,
)
from app.db.phase78_employee_immutable_schema_sync import (
    ensure_phase78_employee_immutable_foundation,
)
from app.db.phase79_timesheet_home_team_schema_sync import (
    ensure_phase79_timesheet_home_team_foundation,
)
from app.db.phase80_post_completion_timesheet_schema_sync import (
    ensure_phase80_post_completion_timesheet_foundation,
)
from app.db.phase81_it_operations_schema_sync import (
    ensure_phase81_it_operations_foundation,
)
from app.db.phase82_it_ownership_schema_sync import (
    ensure_phase82_it_ownership_foundation,
)
from app.db.phase83_it_data_import_schema_sync import (
    ensure_phase83_it_data_import_foundation,
)
from app.db.phase84_project_classification_schema_sync import (
    ensure_phase84_project_classification_foundation,
)
from app.db.phase85_finance_treasury_schema_sync import (
    ensure_phase85_finance_treasury_foundation,
)
from app.db.phase86_finance_capex_asset_link_schema_sync import (
    ensure_phase86_finance_capex_asset_link_foundation,
)
from app.db.phase87_it_software_schema_sync import (
    ensure_phase87_it_software_foundation,
)
from app.db.phase88_it_master_data_schema_sync import (
    ensure_phase88_it_master_data_foundation,
)
from app.db.phase89_resource_shifts_schema_sync import (
    ensure_phase89_resource_shifts_foundation,
)
from app.db.phase90_it_parent_asset_schema_sync import (
    ensure_phase90_it_parent_asset_foundation,
)
from app.db.phase91_finance_software_bridge_schema_sync import (
    ensure_phase91_finance_software_bridge_foundation,
)
from app.db.phase92_it_shared_desk_history_schema_sync import (
    ensure_phase92_it_shared_desk_history_foundation,
)
from app.db.phase93_it_computer_nics_schema_sync import (
    ensure_phase93_it_computer_nics_foundation,
)
from app.db.phase94_it_resource_packages_schema_sync import (
    ensure_phase94_it_resource_packages_foundation,
)
from app.db.phase95_it_asset_number_history_schema_sync import (
    ensure_phase95_it_asset_number_history_foundation,
)
from app.db.phase96_software_installations_schema_sync import (
    ensure_phase96_software_installations_foundation,
)
from app.db.phase97_it_computer_name_history_schema_sync import (
    ensure_phase97_it_computer_name_history_foundation,
)
from app.db.phase_milestone_stage_schema_sync import (
    ensure_phase_milestone_stage_foundation,
)
from app.db.phase98_quote_invoice_enrichment_schema_sync import (
    ensure_phase98_quote_invoice_enrichment_foundation,
)
from app.db.phase99_quote_hours_balance_schema_sync import (
    ensure_phase99_quote_hours_balance_foundation,
)
from app.db.phase100_payment_terms_schema_sync import (
    ensure_phase100_payment_terms_foundation,
)
from app.db.phase101_customer_commercial_schema_sync import (
    ensure_phase101_customer_commercial_foundation,
)
from app.db.phase102_it_provisioning_schema_sync import (
    ensure_phase102_it_provisioning_foundation,
)
from app.db.phase103_workstation_packages_schema_sync import (
    ensure_phase103_workstation_packages_foundation,
)
from app.db.phase104_onboarding_task_workflow_schema_sync import (
    ensure_phase104_onboarding_task_workflow_foundation,
)
from app.db.phase105_inventory_virtual_seat_schema_sync import (
    ensure_phase105_inventory_virtual_seat_foundation,
)
from app.db.phase107_ticket_workflow_schema_sync import (
    ensure_phase107_ticket_workflow_foundation,
)
from app.db.phase108_engineering_management_schema_sync import (
    ensure_phase108_engineering_management_foundation,
)
from app.db.phase109_engineering_skills_schema_sync import (
    ensure_phase109_engineering_skills_foundation,
)
from app.db.phase110_workflow_reconciliation_schema_sync import (
    ensure_phase110_workflow_reconciliation_foundation,
)
from app.db.phase111_ai_assistant_schema_sync import (
    ensure_phase111_ai_assistant_foundation,
)
from app.db.phase112_predictive_schema_sync import (
    ensure_phase112_predictive_foundation,
)
from app.db.phase113_management_schema_sync import (
    ensure_phase113_management_foundation,
)
from app.db.phase114_sales_profile_schema_sync import (
    ensure_phase114_sales_profile_foundation,
)
from app.db.phase115_sales_exception_schema_sync import (
    ensure_phase115_sales_exception_foundation,
)
from app.db.phase116_sales_qualification_schema_sync import (
    ensure_phase116_sales_qualification_foundation,
)
from app.db.phase117_sales_queue_schema_sync import (
    ensure_phase117_sales_queue_foundation,
)
from app.db.phase118_sales_allocation_schema_sync import (
    ensure_phase118_sales_allocation_foundation,
)
from app.db.phase119_sales_contact_schema_sync import (
    ensure_phase119_sales_contact_foundation,
)
from app.db.phase120_sales_work_queue_schema_sync import (
    ensure_phase120_sales_work_queue_foundation,
)
from app.db.phase121_sales_opportunity_schema_sync import (
    ensure_phase121_sales_opportunity_foundation,
)
from app.db.phase122_customer_directory_schema_sync import ensure_phase122_customer_directory
from app.db.phase106_shift_aware_allocation_schema_sync import (
    ensure_phase106_shift_aware_allocation_foundation,
)
from app.db.project_classification_seed import ensure_project_small_task_types
from app.db.schema_sync import (
    ensure_admin_schema,
    ensure_design_roles,
    ensure_production_roles,
    ensure_performance_indexes,
    ensure_design_team,
    ensure_project_lifecycle_schema,
    ensure_project_stage_and_execution_status,
    ensure_placeholder_project_schema,
    ensure_project_timestamps,
    ensure_project_template_schema,
    ensure_project_actual_hours,
    ensure_project_health,
    ensure_non_productive_codes,
    ensure_standard_task_types,
    ensure_timesheet_entry_work_category,
    ensure_timesheet_entry_hours_constraint,
    ensure_timesheet_entry_leave_count,
    ensure_timesheet_entry_timestamps,
    ensure_timesheet_entry_soft_delete,
    ensure_timesheet_approval_comments,
    ensure_team_schema,
    ensure_user_team_schema,
    ensure_user_lifecycle_schema,
    ensure_user_auth_schema,
    ensure_user_access_schema,
)
from app.db.session import engine, sessionmaker


@asynccontextmanager
async def lifespan(app: FastAPI):
    import logging

    logger = logging.getLogger("protrack.startup")

    from app.core.config import assert_production_security
    from app.core.request_context import set_tenant_id
    from app.models.commercial import PROSOHM_TENANT_ID

    # This process serves the existing Prosohm deployment. Startup seeds and
    # sweeps run in that tenant explicitly. HTTP requests do not inherit it:
    # each request clears context and sets the signed-in user's tenant.
    set_tenant_id(PROSOHM_TENANT_ID)

    for problem in assert_production_security():
        logger.warning("SECURITY: %s", problem)

    # Program-level: ensure pdfplumber/pypdf on THIS API process (not per browser).
    from app.core.config import auto_install_dependencies_enabled, enforces_production_security
    from app.core.ensure_runtime_deps import ensure_critical_runtime_dependencies

    enforced = enforces_production_security()
    try:
        # Dependencies are installed at deploy/build time. A developer process
        # may still auto-install; production and staging never do.
        status = ensure_critical_runtime_dependencies(
            auto_install=auto_install_dependencies_enabled()
        )
        if enforced and not status.get("ok"):
            missing = status.get("missing_after") or status.get("missing_before") or []
            names = ", ".join(str(name) for name in missing) or "pdfplumber, pypdf"
            raise RuntimeError(
                "Required packages are not installed: "
                f"{names}. Install them with pip install -r requirements.txt "
                "during deployment, then start ProTrack. Startup does not install packages."
            )
    except Exception:
        logger.exception("Runtime dependency check failed")
        if enforced:
            raise

    try:
        from app.services.finance.document_import_deps import (
            log_document_import_dependency_status,
        )

        log_document_import_dependency_status(logger)
    except Exception:  # noqa: BLE001
        logger.exception("Finance PDF Import dependency probe failed")

    from app.db.schema_guard import uses_startup_schema_sync, assert_postgres_schema_ready

    if not uses_startup_schema_sync(engine):
        # PostgreSQL schema comes from Alembic. Do not create or alter tables here.
        assert_postgres_schema_ready(engine)
        startup_steps = []
    else:
        Base.metadata.create_all(bind=engine)
        startup_steps = [
        # Additive columns read by later ORM-based steps (e.g. phase95 loads Asset).
        (
            "phase105_inventory_virtual_seat",
            ensure_phase105_inventory_virtual_seat_foundation,
        ),
        (
            "phase106_shift_aware_allocation",
            ensure_phase106_shift_aware_allocation_foundation,
        ),
        ("phase107_ticket_workflow", ensure_phase107_ticket_workflow_foundation),
        (
            "phase108_engineering_management",
            ensure_phase108_engineering_management_foundation,
        ),
        # Before phase7: its skill seed inserts through the ORM, which writes the new columns.
        (
            "phase109_engineering_skills",
            ensure_phase109_engineering_skills_foundation,
        ),
        # Milestone lifecycle columns are read by every later step that loads Milestone.
        (
            "phase110_workflow_reconciliation",
            ensure_phase110_workflow_reconciliation_foundation,
        ),
        ("phase111_ai_assistant", ensure_phase111_ai_assistant_foundation),
        # Finding triage columns are read by every step that loads ProjectRiskFinding.
        ("phase112_predictive", ensure_phase112_predictive_foundation),
        ("phase113_management", ensure_phase113_management_foundation),
        ("phase114_sales_profile", ensure_phase114_sales_profile_foundation),
        ("phase115_sales_exception", ensure_phase115_sales_exception_foundation),
        ("phase116_sales_qualification", ensure_phase116_sales_qualification_foundation),
        ("phase117_sales_queue", ensure_phase117_sales_queue_foundation),
        ("phase118_sales_allocation", ensure_phase118_sales_allocation_foundation),
        ("phase119_sales_contact", ensure_phase119_sales_contact_foundation),
        ("phase120_sales_work_queue", ensure_phase120_sales_work_queue_foundation),
        ("phase121_sales_opportunity", ensure_phase121_sales_opportunity_foundation),
        ("phase122_customer_directory", ensure_phase122_customer_directory),
        ("project_actual_hours", ensure_project_actual_hours),
        ("project_health", ensure_project_health),
        ("timesheet_approval_comments", ensure_timesheet_approval_comments),
        ("design_roles", ensure_design_roles),
        ("production_roles", ensure_production_roles),
        ("admin_schema", ensure_admin_schema),
        ("project_template_schema", ensure_project_template_schema),
        ("project_lifecycle_schema", ensure_project_lifecycle_schema),
        ("project_stage_and_execution_status", ensure_project_stage_and_execution_status),
        ("placeholder_project_schema", ensure_placeholder_project_schema),
        ("project_timestamps", ensure_project_timestamps),
        ("team_schema", ensure_team_schema),
        ("user_team_schema", ensure_user_team_schema),
        ("user_lifecycle_schema", ensure_user_lifecycle_schema),
        ("user_auth_schema", ensure_user_auth_schema),
        ("user_access_schema", ensure_user_access_schema),
        ("phase15_working_model", ensure_phase15_working_model_foundation),
        ("timesheet_entry_work_category", ensure_timesheet_entry_work_category),
        ("timesheet_entry_hours_constraint", ensure_timesheet_entry_hours_constraint),
        ("timesheet_entry_timestamps", ensure_timesheet_entry_timestamps),
        ("timesheet_entry_soft_delete", ensure_timesheet_entry_soft_delete),
        ("phase16_timesheet_contribution", ensure_phase16_timesheet_contribution_foundation),
        ("non_productive_codes", ensure_non_productive_codes),
        ("timesheet_entry_leave_count", ensure_timesheet_entry_leave_count),
        ("phase14_kpi", ensure_phase14_kpi_foundation),
        ("standard_task_types", ensure_standard_task_types),
        ("phase7", ensure_phase7_foundation),
        ("phase8", ensure_phase8_foundation),
        ("phase9", ensure_phase9_foundation),
        ("phase10_milestone", ensure_phase10_milestone_foundation),
        ("email_foundation", ensure_email_foundation),
        ("email_communication", ensure_email_communication_foundation),
        ("phase13_multi_team", ensure_phase13_multi_team_foundation),
        ("phase17_ebmp_finance", ensure_phase17_ebmp_finance_foundation),
        ("phase91_finance_software_bridge", ensure_phase91_finance_software_bridge_foundation),
        ("phase18_finance_annual_plan", ensure_phase18_finance_annual_plan_foundation),
        ("phase19_timesheet_report_inclusion", ensure_phase19_timesheet_report_inclusion_foundation),
        ("project_complexity", ensure_project_complexity),
        ("project_workorder_metadata", ensure_project_workorder_metadata),
        ("phase22_finance_rebuild", ensure_phase22_finance_rebuild_foundation),
        ("phase23_finance_team_scope", ensure_phase23_finance_team_scope_foundation),
        ("phase24_user_requires_salary", ensure_phase24_user_requires_salary_foundation),
        ("phase25_expense_purchase_date", ensure_phase25_expense_purchase_date_foundation),
        ("phase26_customer_currency", ensure_phase26_customer_currency_foundation),
        ("phase27_fx_rate_backfill", ensure_phase27_fx_rate_backfill),
        ("phase28_team_member_billable", ensure_phase28_team_member_billable_foundation),
        ("phase29_quote_team", ensure_phase29_quote_team_foundation),
        ("phase30_quote_external_number", ensure_phase30_quote_external_number_foundation),
        ("phase31_overhead_role_billable", ensure_phase31_overhead_role_billable_backfill),
        ("phase32_finance_quarterly_fee_bands", ensure_phase32_finance_quarterly_fee_bands_foundation),
        ("phase33_management_team", ensure_phase33_management_team_foundation),
        ("phase34_quote_quoted_date", ensure_phase34_quote_quoted_date_foundation),
        ("phase35_overhead_team_merge", ensure_phase35_overhead_team_merge_foundation),
        ("phase36_team_membership_periods", ensure_phase36_team_membership_periods_foundation),
        ("phase37_performance_reviews", ensure_phase37_performance_reviews_foundation),
        ("phase38_performance_review_enhancements", ensure_phase38_performance_review_enhancements),
        ("phase39_performance_review_projects", ensure_phase39_performance_review_projects_foundation),
        ("phase40_performance_review_form", ensure_phase40_performance_review_form_foundation),
        ("phase41_performance_review_experience", ensure_phase41_performance_review_experience_foundation),
        ("phase42_performance_skill_matrix", ensure_phase42_performance_skill_matrix_foundation),
        ("phase43_quote_invoiced_date", ensure_phase43_quote_invoiced_date_foundation),
        ("phase44_quote_invoicing", ensure_phase44_quote_invoicing_foundation),
        ("phase45_performance_review_engine", ensure_phase45_performance_review_engine_foundation),
        ("phase46_org_department", ensure_phase46_org_department_foundation),
        ("phase47_user_lifecycle", ensure_phase47_user_lifecycle_foundation),
        ("phase48_compensation_change", ensure_phase48_compensation_change_foundation),
        ("phase49_role_hierarchy", ensure_phase49_role_hierarchy_foundation),
        ("phase50_security_foundation", ensure_phase50_security_foundation),
        ("phase51_department_standardization", ensure_phase51_department_standardization),
        ("phase52_ticketing", ensure_phase52_ticketing_foundation),
        ("phase53_ticket_routing", ensure_phase53_ticket_routing_foundation),
        ("phase54_onboarding", ensure_phase54_onboarding_foundation),
        ("phase55_exit_process", ensure_phase55_exit_process_foundation),
        ("phase56_hr_process_control", ensure_phase56_hr_process_control_foundation),
        ("phase57_background_jobs", ensure_phase57_background_jobs_foundation),
        ("phase58_r3_portfolio", ensure_phase58_r3_portfolio_foundation),
        ("phase59_r4_enterprise", ensure_phase59_r4_enterprise_foundation),
        ("phase60_quote_payment", ensure_phase60_quote_payment_foundation),
        ("phase61_quote_partial_payments", ensure_phase61_quote_partial_payments_foundation),
        ("phase62_employee_training", ensure_phase62_employee_training_foundation),
        ("phase63_corporate_tax", ensure_phase63_corporate_tax_foundation),
        ("phase64_finance_planning_scenarios", ensure_phase64_finance_planning_scenarios_foundation),
        ("phase65_hr_form_publish", ensure_phase65_hr_form_publish_foundation),
        ("phase66_stream_numbering", ensure_phase66_stream_numbering_foundation),
        ("phase67_employee_offboard", ensure_phase67_employee_offboard_foundation),
        ("phase68_exit_interview_assessment", ensure_phase68_exit_interview_assessment_foundation),
        ("phase69_commercial_tenancy", ensure_phase69_commercial_tenancy_foundation),
        ("phase70_tenant_id", ensure_phase70_tenant_id_foundation),
        ("phase71_tenant_unique", ensure_phase71_tenant_unique_foundation),
        ("phase72_public_api_webhooks", ensure_phase72_public_api_webhooks_foundation),
        ("phase73_webhook_retry", ensure_phase73_webhook_retry_foundation),
        ("phase74_pg_rls", ensure_phase74_pg_rls_foundation),
        ("phase75_commercial_readiness", ensure_phase75_commercial_readiness_foundation),
        ("phase76_stream_platform", ensure_phase76_stream_platform_foundation),
        ("phase77_command_center", ensure_phase77_command_center_foundation),
        ("phase78_employee_immutable", ensure_phase78_employee_immutable_foundation),
        ("phase79_timesheet_home_team", ensure_phase79_timesheet_home_team_foundation),
        ("phase80_post_completion_timesheet", ensure_phase80_post_completion_timesheet_foundation),
        ("phase81_it_operations", ensure_phase81_it_operations_foundation),
        ("phase82_it_ownership", ensure_phase82_it_ownership_foundation),
        ("phase83_it_data_import", ensure_phase83_it_data_import_foundation),
        ("phase84_project_classification", ensure_phase84_project_classification_foundation),
        ("phase85_finance_treasury", ensure_phase85_finance_treasury_foundation),
        ("phase86_finance_capex_asset_link", ensure_phase86_finance_capex_asset_link_foundation),
        ("phase87_it_software", ensure_phase87_it_software_foundation),
        ("phase88_it_master_data", ensure_phase88_it_master_data_foundation),
        ("phase89_resource_shifts", ensure_phase89_resource_shifts_foundation),
        ("phase90_it_parent_asset", ensure_phase90_it_parent_asset_foundation),
        ("phase92_it_shared_desk_history", ensure_phase92_it_shared_desk_history_foundation),
        ("phase93_it_computer_nics", ensure_phase93_it_computer_nics_foundation),
        ("phase94_it_resource_packages", ensure_phase94_it_resource_packages_foundation),
        ("phase95_it_asset_number_history", ensure_phase95_it_asset_number_history_foundation),
        ("phase96_software_installations", ensure_phase96_software_installations_foundation),
        ("phase97_it_computer_name_history", ensure_phase97_it_computer_name_history_foundation),
        ("phase_milestone_stage", ensure_phase_milestone_stage_foundation),
        ("phase98_quote_invoice_enrichment", ensure_phase98_quote_invoice_enrichment_foundation),
        ("phase99_quote_hours_balance", ensure_phase99_quote_hours_balance_foundation),
        ("phase100_payment_terms", ensure_phase100_payment_terms_foundation),
        ("phase101_customer_commercial", ensure_phase101_customer_commercial_foundation),
        ("phase102_it_provisioning", ensure_phase102_it_provisioning_foundation),
        ("phase103_workstation_packages", ensure_phase103_workstation_packages_foundation),
        (
            "phase104_onboarding_task_workflow",
            ensure_phase104_onboarding_task_workflow_foundation,
        ),
        ("performance_indexes", ensure_performance_indexes),
    ]

    failures: list[str] = []
    for name, step in startup_steps:
        try:
            step(engine)
        except Exception:
            failures.append(name)
            logger.exception("Startup schema step failed: %s", name)

    if ENABLE_DEMO_SEED:
        try:
            ensure_design_team(engine)
        except Exception:
            failures.append("design_team_seed")
            logger.exception("Demo design team seed failed")

    seed_session = sessionmaker(bind=engine)()
    try:
        ensure_engineering_streams(seed_session)
        ensure_project_small_task_types(seed_session)
        seed_session.commit()
        ensure_project_types_and_templates(seed_session, create_missing_customers=False)
        validate_project_template_health(seed_session)
    except Exception:
        seed_session.rollback()
        failures.append("project_template_seed")
        logger.exception("Project template seed/validation failed")
    finally:
        seed_session.close()

    if failures:
        logger.error(
            "ProTrack API started with schema step failures: %s. "
            "Login/API may still work; fix and restart before release.",
            ", ".join(failures),
        )
    else:
        logger.info("ProTrack API startup schema sync completed successfully")

    # Best-effort: store today's live FX so quote/expense writes lock current market rates.
    try:
        from app.services.finance.fx_live_service import live_fx_enabled, refresh_live_fx_rates

        if live_fx_enabled():
            fx_session = sessionmaker(bind=engine)()
            try:
                summary = refresh_live_fx_rates(fx_session)
                fx_session.commit()
                logger.info(
                    "Live FX refresh %s: +%s new, ~%s updated, fail=%s",
                    summary.get("effective_date"),
                    summary.get("created"),
                    summary.get("updated"),
                    summary.get("failed") or "-",
                )
            except Exception:
                fx_session.rollback()
                logger.exception("Live FX refresh skipped (seed/manual rates still apply)")
            finally:
                fx_session.close()
    except Exception:
        logger.exception("Live FX module unavailable at startup")

    lifecycle_session = sessionmaker(bind=engine)()
    try:
        from app.services.employee_offboard_service import apply_due_offboards
        from app.services.user_change_service import (
            apply_due_compensation,
            apply_due_lifecycle,
        )

        apply_due_lifecycle(lifecycle_session)
        apply_due_compensation(lifecycle_session)
        apply_due_offboards(lifecycle_session)
        lifecycle_session.commit()
    except Exception:
        lifecycle_session.rollback()
        logger.exception("Apply-due lifecycle / compensation / offboard sweep failed")
    finally:
        lifecycle_session.close()

    commercial_session = sessionmaker(bind=engine)()
    try:
        from app.models.commercial import PROSOHM_TENANT_ID
        from app.services import feature_flag_service, tenant_service

        tenant_service.ensure_prosohm_tenant(commercial_session)
        from app.services import tenant_pack_service

        tenant_pack_service.ensure_tenant_config_defaults(commercial_session)
        feature_flag_service.ensure_tenant_flags(commercial_session, PROSOHM_TENANT_ID)
        commercial_session.commit()
    except Exception:
        commercial_session.rollback()
        logger.exception("Commercial tenant / feature-flag seed failed")
    finally:
        commercial_session.close()

    reminder_session = sessionmaker(bind=engine)()
    try:
        from app.services.finance.quote_invoicing_notifier import notify_uninvoiced_quotes
        from app.services.finance.quote_payment_notifier import notify_unpaid_quotes

        notify_uninvoiced_quotes(reminder_session)
        notify_unpaid_quotes(reminder_session)
        reminder_session.commit()
    except Exception:
        reminder_session.rollback()
        logger.exception("Quote invoicing / payment reminder step failed")
    finally:
        reminder_session.close()

    sla_session = sessionmaker(bind=engine)()
    try:
        from app.services.ticket_workflow_service import (
            ensure_default_sla_policies,
            run_sla_sweep,
        )

        ensure_default_sla_policies(sla_session)
        run_sla_sweep(sla_session)
        sla_session.commit()
    except Exception:
        sla_session.rollback()
        logger.exception("Ticket SLA sweep failed")
    finally:
        sla_session.close()

    yield


app = FastAPI(
    title="ProTrack API",
    description="Engineering management platform API for Prosohm Projects Pvt. Ltd.",
    version=f"{APP_VERSION}-{RELEASE_CANDIDATE.lower()}",
    lifespan=lifespan,
    swagger_ui_parameters={
        "persistAuthorization": True,
        "displayRequestDuration": True,
    },
    swagger_ui_init_oauth={
        "usePkceWithAuthorizationCodeGrant": False,
    },
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description or "",
        routes=app.routes,
    )
    app.openapi_schema = fix_ref_siblings(schema)
    return app.openapi_schema


app.openapi = custom_openapi

# --- Rate limiting ----------------------------------------------------------
# Imported via app.core.rate_limit so a missing slowapi degrades gracefully
# instead of crashing startup.
from app.core.rate_limit import (
    RateLimitExceeded,
    limiter,
    rate_limit_exceeded_handler,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# --- Middleware (outermost first) -------------------------------------------
from app.core.config import TRUSTED_HOSTS
from app.core.security_middleware import (
    BodySizeLimitMiddleware,
    SecurityHeadersMiddleware,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(BodySizeLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if TRUSTED_HOSTS:
    from fastapi.middleware.trustedhost import TrustedHostMiddleware

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=TRUSTED_HOSTS)

app.include_router(api_router, prefix="/api/v1")
app.include_router(public_api_router, prefix="/api/public/v1")

# The uploads directory is intentionally NOT mounted as a public static route.
# Serving it unauthenticated exposed every stored file (and enabled stored-XSS
# via uploaded SVGs). The only public asset — the company logo — is served
# through the permission-aware /api/v1/settings/company/logo endpoint instead.
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
if not os.access(UPLOAD_DIR, os.W_OK):
    import logging

    logging.getLogger("protrack.startup").warning(
        "PROTRACK_UPLOAD_DIR is not writable: %s — set a persistent volume path in production.",
        UPLOAD_DIR,
    )


@app.get("/health")
def health_check():
    """Load-balancer friendly health: shallow DB ping + upload dir writable."""
    from sqlalchemy import text

    from app.core.config import UPLOAD_DIR as _upload_dir
    from app.db.session import SessionLocal

    checks: dict[str, object] = {
        "database": "ok",
        "upload_dir_writable": True,
    }
    status = "ok"
    try:
        db = SessionLocal()
        try:
            db.scalar(text("SELECT 1"))
        finally:
            db.close()
    except Exception as exc:
        checks["database"] = f"error: {exc.__class__.__name__}"
        status = "degraded"

    try:
        _upload_dir.mkdir(parents=True, exist_ok=True)
        probe = _upload_dir / ".health_write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except Exception as exc:
        checks["upload_dir_writable"] = False
        checks["upload_dir_error"] = exc.__class__.__name__
        if status == "ok":
            status = "degraded"

    try:
        from app.services.finance.document_import_deps import (
            probe_document_import_dependencies,
        )

        doc_import = probe_document_import_dependencies()
        checks["document_import"] = doc_import
        if not doc_import.get("available"):
            if status == "ok":
                status = "degraded"
    except Exception as exc:  # noqa: BLE001
        checks["document_import"] = {
            "available": False,
            "error": exc.__class__.__name__,
        }

    return {
        "status": status,
        "app": "ProTrack",
        "version": APP_VERSION,
        "release": RELEASE_CANDIDATE,
        "internal_release": INTERNAL_RELEASE,
        "checks": checks,
    }
