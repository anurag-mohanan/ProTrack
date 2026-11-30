/** Module and special-permission keys (mirrors backend app/core/access_control.py). */

export const MODULE_DASHBOARD = 'dashboard';
export const MODULE_PROJECTS = 'projects';
export const MODULE_ARCHIVED_PROJECTS = 'archived_projects';
export const MODULE_TIMESHEETS = 'timesheets';
export const MODULE_WORKLOAD = 'workload';
export const MODULE_RESOURCE_PLANNING = 'resource_planning';
export const MODULE_REPORTS = 'reports';
export const MODULE_SYSTEM_ADMINISTRATION = 'system_administration';
export const MODULE_FINANCIAL_PLANNING = 'financial_planning';
export const MODULE_HUMAN_RESOURCES = 'human_resources';
export const MODULE_REPORTS_ANALYTICS = 'reports_analytics';
export const MODULE_PLANNING_BOARD = 'planning_board';
export const MODULE_CALENDAR = 'calendar';
export const MODULE_PERFORMANCE = 'performance';
export const MODULE_TICKETS = 'tickets';
export const MODULE_IT_OPERATIONS = 'it_operations';

export type ModuleKey =
  | typeof MODULE_DASHBOARD
  | typeof MODULE_PROJECTS
  | typeof MODULE_ARCHIVED_PROJECTS
  | typeof MODULE_TIMESHEETS
  | typeof MODULE_WORKLOAD
  | typeof MODULE_RESOURCE_PLANNING
  | typeof MODULE_REPORTS
  | typeof MODULE_SYSTEM_ADMINISTRATION
  | typeof MODULE_FINANCIAL_PLANNING
  | typeof MODULE_HUMAN_RESOURCES
  | typeof MODULE_REPORTS_ANALYTICS
  | typeof MODULE_PLANNING_BOARD
  | typeof MODULE_CALENDAR
  | typeof MODULE_PERFORMANCE
  | typeof MODULE_TICKETS
  | typeof MODULE_IT_OPERATIONS;

export const ALL_MODULES: ModuleKey[] = [
  MODULE_DASHBOARD,
  MODULE_PROJECTS,
  MODULE_ARCHIVED_PROJECTS,
  MODULE_TIMESHEETS,
  MODULE_WORKLOAD,
  MODULE_RESOURCE_PLANNING,
  MODULE_REPORTS,
  MODULE_SYSTEM_ADMINISTRATION,
  MODULE_FINANCIAL_PLANNING,
  MODULE_HUMAN_RESOURCES,
  MODULE_REPORTS_ANALYTICS,
  MODULE_PLANNING_BOARD,
  MODULE_CALENDAR,
  MODULE_PERFORMANCE,
  MODULE_TICKETS,
  MODULE_IT_OPERATIONS,
];

export const MODULE_LABELS: Record<ModuleKey, string> = {
  [MODULE_DASHBOARD]: 'Dashboard',
  [MODULE_PROJECTS]: 'Projects',
  [MODULE_ARCHIVED_PROJECTS]: 'Archived Projects',
  [MODULE_TIMESHEETS]: 'Timesheets',
  [MODULE_WORKLOAD]: 'Workload',
  [MODULE_RESOURCE_PLANNING]: 'Resource Planning',
  [MODULE_REPORTS]: 'Reports',
  [MODULE_SYSTEM_ADMINISTRATION]: 'System Administration',
  [MODULE_FINANCIAL_PLANNING]: 'Finance',
  [MODULE_HUMAN_RESOURCES]: 'Human Resources',
  [MODULE_REPORTS_ANALYTICS]: 'Reports & Analytics',
  [MODULE_PLANNING_BOARD]: 'Planning Board Monitor',
  [MODULE_CALENDAR]: 'Calendar',
  [MODULE_PERFORMANCE]: 'Performance',
  [MODULE_TICKETS]: 'Help Desk',
  [MODULE_IT_OPERATIONS]: 'IT Operations',
};

export const SPECIAL_CREATE_PROJECTS = 'create_projects';
export const SPECIAL_EDIT_PROJECTS = 'edit_projects';
export const SPECIAL_ARCHIVE_PROJECTS = 'archive_projects';
export const SPECIAL_DELETE_PROJECTS = 'delete_projects';
export const SPECIAL_APPROVE_PROJECTS = 'approve_projects';
export const SPECIAL_APPROVE_TIMESHEETS = 'approve_timesheets';
export const SPECIAL_IMPORT_TIMESHEETS = 'import_timesheets';
export const SPECIAL_EXPORT_REPORTS = 'export_reports';
export const SPECIAL_MANAGE_CUSTOMERS = 'manage_customers';
export const SPECIAL_MANAGE_CONTACTS = 'manage_contacts';
export const SPECIAL_MANAGE_TEAMS = 'manage_teams';
export const SPECIAL_MANAGE_USERS = 'manage_users';
export const SPECIAL_MANAGE_COMPANY_SETTINGS = 'manage_company_settings';
export const SPECIAL_MANAGE_PROJECT_SETTINGS = 'manage_project_settings';
export const SPECIAL_VIEW_REPORTS = 'view_reports';
export const SPECIAL_VIEW_RESOURCE_PLANNING = 'view_resource_planning';
export const SPECIAL_MANAGE_PROJECT_TEMPLATES = 'manage_project_templates';
export const SPECIAL_REVISE_ESTIMATES = 'revise_estimates';
export const SPECIAL_APPROVE_BASELINES = 'approve_baselines';
export const SPECIAL_REOPEN_PROJECTS = 'reopen_projects';
export const SPECIAL_MANAGE_STRATEGY = 'manage_strategy';
export const SPECIAL_APPROVE_STRATEGY = 'approve_strategy';
export const SPECIAL_MANAGE_RESOURCE_SHIFTS = 'manage_resource_shifts';
export const SPECIAL_ASSIGN_RESOURCE_SHIFTS = 'assign_resource_shifts';
export const SPECIAL_VIEW_IT_OPERATIONS = 'view_it_operations';
export const SPECIAL_MANAGE_IT_ASSETS = 'manage_it_assets';
export const SPECIAL_ASSIGN_IT_ASSETS = 'assign_it_assets';
export const SPECIAL_RETURN_CUSTOMER_ASSETS = 'return_customer_assets';
export const SPECIAL_MANAGE_IT_NETWORKS = 'manage_it_networks';
export const SPECIAL_ALLOCATE_IT_IPS = 'allocate_it_ips';
export const SPECIAL_MANAGE_IT_ACCOUNTS = 'manage_it_accounts';
export const SPECIAL_GENERATE_IT_CREDENTIALS = 'generate_it_credentials';
export const SPECIAL_MANAGE_IT_REQUESTS = 'manage_it_requests';
export const SPECIAL_VIEW_IT_REPORTS = 'view_it_reports';
export const SPECIAL_MANAGE_IT_SETTINGS = 'manage_it_settings';
export const SPECIAL_MANAGE_IT_DATA_IMPORTS = 'manage_it_data_imports';
export const SPECIAL_MANAGE_IT_INVENTORY = 'manage_it_inventory';
export const SPECIAL_MANAGE_IT_SOFTWARE = 'manage_it_software';
export const SPECIAL_MANAGE_IT_SUPPLIERS = 'manage_it_suppliers';
export const SPECIAL_OVERRIDE_IT_ASSET_NUMBER = 'override_it_asset_number';
export const SPECIAL_VIEW_SALES_PROFILE = 'view_sales_profile';
export const SPECIAL_CREATE_SALES_PROFILE = 'create_sales_profile';
export const SPECIAL_EDIT_SALES_PROFILE = 'edit_sales_profile';
export const SPECIAL_ASSIGN_SALES_OWNER = 'assign_sales_owner';
export const SPECIAL_CHANGE_SALES_ACCOUNT_TYPE = 'change_sales_account_type';
export const SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS = 'change_sales_relationship_status';
export const SPECIAL_CHANGE_SALES_PRIORITY = 'change_sales_priority';
export const SPECIAL_CHANGE_SALES_QUALIFICATION = 'change_sales_qualification';
export const SPECIAL_CHANGE_SALES_RESEARCH = 'change_sales_research';
export const SPECIAL_EDIT_SALES_INTELLIGENCE = 'edit_sales_intelligence';
export const SPECIAL_ADD_SALES_NOTE = 'add_sales_note';
export const SPECIAL_CREATE_SALES_ACTIVITY = 'create_sales_activity';
export const SPECIAL_UPDATE_SALES_ACTIVITY = 'update_sales_activity';
export const SPECIAL_SAVE_SALES_VIEW = 'save_sales_view';
export const SPECIAL_MANAGE_SHARED_SALES_VIEWS = 'manage_shared_sales_views';
export const SPECIAL_VIEW_SALES_PORTFOLIO = 'view_sales_portfolio';
export const SPECIAL_PREVIEW_SALES_ALLOCATION = 'preview_sales_allocation';
export const SPECIAL_EXECUTE_SALES_ALLOCATION = 'execute_sales_allocation';
export const SPECIAL_SET_SALES_ALLOCATION_TARGET = 'set_sales_allocation_target';
export const SPECIAL_VIEW_SALES_ALLOCATION_HISTORY = 'view_sales_allocation_history';
export const SPECIAL_VIEW_SALES_CONTACTS = 'view_sales_contacts';
export const SPECIAL_CREATE_SALES_CONTACT = 'create_sales_contact';
export const SPECIAL_EDIT_SALES_CONTACT = 'edit_sales_contact';
export const SPECIAL_ASSIGN_SALES_CONTACT_OWNER = 'assign_sales_contact_owner';
export const SPECIAL_EDIT_SALES_CONTACT_ROLES = 'edit_sales_contact_roles';
export const SPECIAL_EDIT_SALES_CONTACT_INFLUENCE = 'edit_sales_contact_influence';
export const SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP = 'edit_sales_contact_relationship';
export const SPECIAL_ADD_SALES_CONTACT_NOTE = 'add_sales_contact_note';
export const SPECIAL_CREATE_SALES_CONTACT_ACTIVITY = 'create_sales_contact_activity';
export const SPECIAL_BULK_UPDATE_SALES_CONTACTS = 'bulk_update_sales_contacts';
export const SPECIAL_CONFIGURE_SALES_LOOKUPS = 'configure_sales_lookups';

export type SpecialPermissionKey =
  | typeof SPECIAL_CREATE_PROJECTS
  | typeof SPECIAL_EDIT_PROJECTS
  | typeof SPECIAL_ARCHIVE_PROJECTS
  | typeof SPECIAL_DELETE_PROJECTS
  | typeof SPECIAL_APPROVE_PROJECTS
  | typeof SPECIAL_APPROVE_TIMESHEETS
  | typeof SPECIAL_IMPORT_TIMESHEETS
  | typeof SPECIAL_EXPORT_REPORTS
  | typeof SPECIAL_MANAGE_CUSTOMERS
  | typeof SPECIAL_MANAGE_CONTACTS
  | typeof SPECIAL_MANAGE_TEAMS
  | typeof SPECIAL_MANAGE_USERS
  | typeof SPECIAL_MANAGE_COMPANY_SETTINGS
  | typeof SPECIAL_MANAGE_PROJECT_SETTINGS
  | typeof SPECIAL_VIEW_REPORTS
  | typeof SPECIAL_VIEW_RESOURCE_PLANNING
  | typeof SPECIAL_MANAGE_PROJECT_TEMPLATES
  | typeof SPECIAL_REVISE_ESTIMATES
  | typeof SPECIAL_APPROVE_BASELINES
  | typeof SPECIAL_REOPEN_PROJECTS
  | typeof SPECIAL_MANAGE_STRATEGY
  | typeof SPECIAL_APPROVE_STRATEGY
  | typeof SPECIAL_MANAGE_RESOURCE_SHIFTS
  | typeof SPECIAL_ASSIGN_RESOURCE_SHIFTS
  | typeof SPECIAL_VIEW_IT_OPERATIONS
  | typeof SPECIAL_MANAGE_IT_ASSETS
  | typeof SPECIAL_ASSIGN_IT_ASSETS
  | typeof SPECIAL_RETURN_CUSTOMER_ASSETS
  | typeof SPECIAL_MANAGE_IT_NETWORKS
  | typeof SPECIAL_ALLOCATE_IT_IPS
  | typeof SPECIAL_MANAGE_IT_ACCOUNTS
  | typeof SPECIAL_GENERATE_IT_CREDENTIALS
  | typeof SPECIAL_MANAGE_IT_REQUESTS
  | typeof SPECIAL_VIEW_IT_REPORTS
  | typeof SPECIAL_MANAGE_IT_SETTINGS
  | typeof SPECIAL_MANAGE_IT_DATA_IMPORTS
  | typeof SPECIAL_MANAGE_IT_INVENTORY
  | typeof SPECIAL_MANAGE_IT_SOFTWARE
  | typeof SPECIAL_MANAGE_IT_SUPPLIERS
  | typeof SPECIAL_OVERRIDE_IT_ASSET_NUMBER
  | typeof SPECIAL_VIEW_SALES_PROFILE
  | typeof SPECIAL_CREATE_SALES_PROFILE
  | typeof SPECIAL_EDIT_SALES_PROFILE
  | typeof SPECIAL_ASSIGN_SALES_OWNER
  | typeof SPECIAL_CHANGE_SALES_ACCOUNT_TYPE
  | typeof SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS
  | typeof SPECIAL_CHANGE_SALES_PRIORITY
  | typeof SPECIAL_CHANGE_SALES_QUALIFICATION
  | typeof SPECIAL_CHANGE_SALES_RESEARCH
  | typeof SPECIAL_EDIT_SALES_INTELLIGENCE
  | typeof SPECIAL_ADD_SALES_NOTE
  | typeof SPECIAL_CREATE_SALES_ACTIVITY
  | typeof SPECIAL_UPDATE_SALES_ACTIVITY
  | typeof SPECIAL_SAVE_SALES_VIEW
  | typeof SPECIAL_MANAGE_SHARED_SALES_VIEWS
  | typeof SPECIAL_VIEW_SALES_PORTFOLIO
  | typeof SPECIAL_PREVIEW_SALES_ALLOCATION
  | typeof SPECIAL_EXECUTE_SALES_ALLOCATION
  | typeof SPECIAL_SET_SALES_ALLOCATION_TARGET
  | typeof SPECIAL_VIEW_SALES_ALLOCATION_HISTORY
  | typeof SPECIAL_VIEW_SALES_CONTACTS
  | typeof SPECIAL_CREATE_SALES_CONTACT
  | typeof SPECIAL_EDIT_SALES_CONTACT
  | typeof SPECIAL_ASSIGN_SALES_CONTACT_OWNER
  | typeof SPECIAL_EDIT_SALES_CONTACT_ROLES
  | typeof SPECIAL_EDIT_SALES_CONTACT_INFLUENCE
  | typeof SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP
  | typeof SPECIAL_ADD_SALES_CONTACT_NOTE
  | typeof SPECIAL_CREATE_SALES_CONTACT_ACTIVITY
  | typeof SPECIAL_BULK_UPDATE_SALES_CONTACTS
  | typeof SPECIAL_CONFIGURE_SALES_LOOKUPS;

export const ALL_SPECIAL_PERMISSIONS: SpecialPermissionKey[] = [
  SPECIAL_CREATE_PROJECTS,
  SPECIAL_EDIT_PROJECTS,
  SPECIAL_ARCHIVE_PROJECTS,
  SPECIAL_DELETE_PROJECTS,
  SPECIAL_APPROVE_PROJECTS,
  SPECIAL_APPROVE_TIMESHEETS,
  SPECIAL_IMPORT_TIMESHEETS,
  SPECIAL_EXPORT_REPORTS,
  SPECIAL_MANAGE_CUSTOMERS,
  SPECIAL_MANAGE_CONTACTS,
  SPECIAL_MANAGE_TEAMS,
  SPECIAL_MANAGE_USERS,
  SPECIAL_MANAGE_COMPANY_SETTINGS,
  SPECIAL_MANAGE_PROJECT_SETTINGS,
  SPECIAL_VIEW_REPORTS,
  SPECIAL_VIEW_RESOURCE_PLANNING,
  SPECIAL_MANAGE_PROJECT_TEMPLATES,
  SPECIAL_REVISE_ESTIMATES,
  SPECIAL_APPROVE_BASELINES,
  SPECIAL_REOPEN_PROJECTS,
  SPECIAL_MANAGE_STRATEGY,
  SPECIAL_APPROVE_STRATEGY,
  SPECIAL_MANAGE_RESOURCE_SHIFTS,
  SPECIAL_ASSIGN_RESOURCE_SHIFTS,
  SPECIAL_VIEW_IT_OPERATIONS,
  SPECIAL_MANAGE_IT_ASSETS,
  SPECIAL_ASSIGN_IT_ASSETS,
  SPECIAL_RETURN_CUSTOMER_ASSETS,
  SPECIAL_MANAGE_IT_NETWORKS,
  SPECIAL_ALLOCATE_IT_IPS,
  SPECIAL_MANAGE_IT_ACCOUNTS,
  SPECIAL_GENERATE_IT_CREDENTIALS,
  SPECIAL_MANAGE_IT_REQUESTS,
  SPECIAL_VIEW_IT_REPORTS,
  SPECIAL_MANAGE_IT_SETTINGS,
  SPECIAL_MANAGE_IT_DATA_IMPORTS,
  SPECIAL_MANAGE_IT_INVENTORY,
  SPECIAL_MANAGE_IT_SOFTWARE,
  SPECIAL_MANAGE_IT_SUPPLIERS,
  SPECIAL_OVERRIDE_IT_ASSET_NUMBER,
  SPECIAL_VIEW_SALES_PROFILE,
  SPECIAL_CREATE_SALES_PROFILE,
  SPECIAL_EDIT_SALES_PROFILE,
  SPECIAL_ASSIGN_SALES_OWNER,
  SPECIAL_CHANGE_SALES_ACCOUNT_TYPE,
  SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS,
  SPECIAL_CHANGE_SALES_PRIORITY,
  SPECIAL_CHANGE_SALES_QUALIFICATION,
  SPECIAL_CHANGE_SALES_RESEARCH,
  SPECIAL_EDIT_SALES_INTELLIGENCE,
  SPECIAL_ADD_SALES_NOTE,
  SPECIAL_CREATE_SALES_ACTIVITY,
  SPECIAL_UPDATE_SALES_ACTIVITY,
  SPECIAL_SAVE_SALES_VIEW,
  SPECIAL_MANAGE_SHARED_SALES_VIEWS,
  SPECIAL_VIEW_SALES_PORTFOLIO,
  SPECIAL_PREVIEW_SALES_ALLOCATION,
  SPECIAL_EXECUTE_SALES_ALLOCATION,
  SPECIAL_SET_SALES_ALLOCATION_TARGET,
  SPECIAL_VIEW_SALES_ALLOCATION_HISTORY,
  SPECIAL_VIEW_SALES_CONTACTS,
  SPECIAL_CREATE_SALES_CONTACT,
  SPECIAL_EDIT_SALES_CONTACT,
  SPECIAL_ASSIGN_SALES_CONTACT_OWNER,
  SPECIAL_EDIT_SALES_CONTACT_ROLES,
  SPECIAL_EDIT_SALES_CONTACT_INFLUENCE,
  SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP,
  SPECIAL_ADD_SALES_CONTACT_NOTE,
  SPECIAL_CREATE_SALES_CONTACT_ACTIVITY,
  SPECIAL_BULK_UPDATE_SALES_CONTACTS,
  SPECIAL_CONFIGURE_SALES_LOOKUPS,
];

export const SPECIAL_PERMISSION_LABELS: Record<SpecialPermissionKey, string> = {
  [SPECIAL_CREATE_PROJECTS]: 'Create Projects',
  [SPECIAL_EDIT_PROJECTS]: 'Edit Projects',
  [SPECIAL_ARCHIVE_PROJECTS]: 'Archive Projects',
  [SPECIAL_DELETE_PROJECTS]: 'Delete Projects',
  [SPECIAL_APPROVE_PROJECTS]: 'Approve Projects',
  [SPECIAL_APPROVE_TIMESHEETS]: 'Approve Timesheets',
  [SPECIAL_IMPORT_TIMESHEETS]: 'Import Timesheets',
  [SPECIAL_EXPORT_REPORTS]: 'Export Reports',
  [SPECIAL_MANAGE_CUSTOMERS]: 'Manage Customers',
  [SPECIAL_MANAGE_CONTACTS]: 'Manage Contacts',
  [SPECIAL_MANAGE_TEAMS]: 'Manage Teams',
  [SPECIAL_MANAGE_USERS]: 'Manage Users',
  [SPECIAL_MANAGE_COMPANY_SETTINGS]: 'Manage Company Settings',
  [SPECIAL_MANAGE_PROJECT_SETTINGS]: 'Manage Project Settings',
  [SPECIAL_VIEW_REPORTS]: 'View Reports',
  [SPECIAL_VIEW_RESOURCE_PLANNING]: 'View Resource Planning',
  [SPECIAL_MANAGE_PROJECT_TEMPLATES]: 'Manage Project Templates',
  [SPECIAL_REVISE_ESTIMATES]: 'Revise Stage Estimates',
  [SPECIAL_APPROVE_BASELINES]: 'Approve Baseline Revisions',
  [SPECIAL_REOPEN_PROJECTS]: 'Reopen Completed Projects',
  [SPECIAL_MANAGE_STRATEGY]: 'Manage Objectives, Reviews and Actions',
  [SPECIAL_APPROVE_STRATEGY]: 'Approve Targets and Finalise Reviews',
  [SPECIAL_MANAGE_RESOURCE_SHIFTS]: 'Manage Resource Shifts',
  [SPECIAL_ASSIGN_RESOURCE_SHIFTS]: 'Assign Resource Shifts',
  [SPECIAL_VIEW_IT_OPERATIONS]: 'View IT Operations',
  [SPECIAL_MANAGE_IT_ASSETS]: 'Manage IT Assets',
  [SPECIAL_ASSIGN_IT_ASSETS]: 'Assign IT Assets',
  [SPECIAL_RETURN_CUSTOMER_ASSETS]: 'Return Customer Assets',
  [SPECIAL_MANAGE_IT_NETWORKS]: 'Manage IT Networks',
  [SPECIAL_ALLOCATE_IT_IPS]: 'Allocate IT IPs',
  [SPECIAL_MANAGE_IT_ACCOUNTS]: 'Manage IT Accounts',
  [SPECIAL_GENERATE_IT_CREDENTIALS]: 'Generate IT Credentials',
  [SPECIAL_MANAGE_IT_REQUESTS]: 'Manage IT Requests',
  [SPECIAL_VIEW_IT_REPORTS]: 'View IT Reports',
  [SPECIAL_MANAGE_IT_SETTINGS]: 'Manage IT Settings',
  [SPECIAL_MANAGE_IT_DATA_IMPORTS]: 'Manage IT Data Imports',
  [SPECIAL_MANAGE_IT_INVENTORY]: 'Manage IT Inventory',
  [SPECIAL_MANAGE_IT_SOFTWARE]: 'Manage IT Software',
  [SPECIAL_MANAGE_IT_SUPPLIERS]: 'Manage IT Suppliers',
  [SPECIAL_OVERRIDE_IT_ASSET_NUMBER]: 'Override IT Asset Number',
  [SPECIAL_VIEW_SALES_PROFILE]: 'View Sales Profile',
  [SPECIAL_CREATE_SALES_PROFILE]: 'Create Sales Profile',
  [SPECIAL_EDIT_SALES_PROFILE]: 'Edit Sales Notes',
  [SPECIAL_ASSIGN_SALES_OWNER]: 'Assign Sales Owner',
  [SPECIAL_CHANGE_SALES_ACCOUNT_TYPE]: 'Change Account Type',
  [SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS]: 'Change Relationship Status',
  [SPECIAL_CHANGE_SALES_PRIORITY]: 'Change Account Potential',
  [SPECIAL_CHANGE_SALES_QUALIFICATION]: 'Change Sales Qualification',
  [SPECIAL_CHANGE_SALES_RESEARCH]: 'Change Research Status',
  [SPECIAL_EDIT_SALES_INTELLIGENCE]: 'Edit Account Intelligence',
  [SPECIAL_ADD_SALES_NOTE]: 'Add Sales Notes',
  [SPECIAL_CREATE_SALES_ACTIVITY]: 'Record Sales Activities',
  [SPECIAL_UPDATE_SALES_ACTIVITY]: 'Update Sales Activities',
  [SPECIAL_SAVE_SALES_VIEW]: 'Save Sales Views',
  [SPECIAL_MANAGE_SHARED_SALES_VIEWS]: 'Manage Shared Sales Views',
  [SPECIAL_VIEW_SALES_PORTFOLIO]: 'View Sales Portfolios',
  [SPECIAL_PREVIEW_SALES_ALLOCATION]: 'Preview Sales Allocations',
  [SPECIAL_EXECUTE_SALES_ALLOCATION]: 'Allocate Sales Accounts',
  [SPECIAL_SET_SALES_ALLOCATION_TARGET]: 'Set Sales Allocation Targets',
  [SPECIAL_VIEW_SALES_ALLOCATION_HISTORY]: 'View Sales Allocation History',
  [SPECIAL_VIEW_SALES_CONTACTS]: 'View Sales Contacts',
  [SPECIAL_CREATE_SALES_CONTACT]: 'Create Sales Contacts',
  [SPECIAL_EDIT_SALES_CONTACT]: 'Edit Sales Contacts',
  [SPECIAL_ASSIGN_SALES_CONTACT_OWNER]: 'Assign Sales Contact Owners',
  [SPECIAL_EDIT_SALES_CONTACT_ROLES]: 'Edit Sales Contact Roles',
  [SPECIAL_EDIT_SALES_CONTACT_INFLUENCE]: 'Edit Sales Contact Influence',
  [SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP]: 'Edit Sales Contact Relationship',
  [SPECIAL_ADD_SALES_CONTACT_NOTE]: 'Add Sales Contact Notes',
  [SPECIAL_CREATE_SALES_CONTACT_ACTIVITY]: 'Record Sales Contact Activities',
  [SPECIAL_BULK_UPDATE_SALES_CONTACTS]: 'Bulk Update Sales Contacts',
  [SPECIAL_CONFIGURE_SALES_LOOKUPS]: 'Configure Sales Classifications',
};

export const PATH_MODULE_MAP: Record<string, ModuleKey> = {
  '/dashboard': MODULE_DASHBOARD,
  '/projects/archived': MODULE_ARCHIVED_PROJECTS,
  '/projects': MODULE_PROJECTS,
  '/timesheets/month': MODULE_TIMESHEETS,
  '/timesheets': MODULE_TIMESHEETS,
  '/workload': MODULE_WORKLOAD,
  '/resource-planning': MODULE_RESOURCE_PLANNING,
  '/reports': MODULE_REPORTS,
  '/calendar': MODULE_CALENDAR,
  '/finance': MODULE_FINANCIAL_PLANNING,
  '/hr': MODULE_HUMAN_RESOURCES,
  '/analytics': MODULE_REPORTS_ANALYTICS,
  '/planning-board': MODULE_PLANNING_BOARD,
  '/performance': MODULE_PERFORMANCE,
  '/help-desk': MODULE_TICKETS,
  '/it': MODULE_IT_OPERATIONS,
};

export function moduleForPath(pathname: string): ModuleKey | null {
  if (pathname.startsWith('/admin')) {
    return MODULE_SYSTEM_ADMINISTRATION;
  }
  const sorted = Object.entries(PATH_MODULE_MAP).sort(
    (left, right) => right[0].length - left[0].length,
  );
  for (const [prefix, module] of sorted) {
    if (pathname === prefix || pathname.startsWith(`${prefix}/`)) {
      return module;
    }
  }
  return null;
}
