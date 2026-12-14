import type { SvgIconComponent } from '@mui/icons-material';
import AssessmentRoundedIcon from '@mui/icons-material/AssessmentRounded';
import DashboardRoundedIcon from '@mui/icons-material/DashboardRounded';
import FolderRoundedIcon from '@mui/icons-material/FolderRounded';
import ScheduleRoundedIcon from '@mui/icons-material/ScheduleRounded';
import GroupsRoundedIcon from '@mui/icons-material/GroupsRounded';
import AccountBalanceRoundedIcon from '@mui/icons-material/AccountBalanceRounded';
import BadgeRoundedIcon from '@mui/icons-material/BadgeRounded';
import PsychologyRoundedIcon from '@mui/icons-material/PsychologyRounded';
import AccountTreeRoundedIcon from '@mui/icons-material/AccountTreeRounded';
import InsightsRoundedIcon from '@mui/icons-material/InsightsRounded';
import SupportAgentRoundedIcon from '@mui/icons-material/SupportAgentRounded';
import TimelineRoundedIcon from '@mui/icons-material/TimelineRounded';
import FactCheckRoundedIcon from '@mui/icons-material/FactCheckRounded';
import DevicesOtherRoundedIcon from '@mui/icons-material/DevicesOtherRounded';
import InventoryRoundedIcon from '@mui/icons-material/InventoryRounded';
import SettingsRoundedIcon from '@mui/icons-material/SettingsRounded';
import AppsRoundedIcon from '@mui/icons-material/AppsRounded';
import SmartToyRoundedIcon from '@mui/icons-material/SmartToyRounded';
import BusinessRoundedIcon from '@mui/icons-material/BusinessRounded';
import type { CurrentUser } from '../types';
import {
  ALL_MODULES,
  ALL_SPECIAL_PERMISSIONS,
  MODULE_ARCHIVED_PROJECTS,
  MODULE_DASHBOARD,
  MODULE_FINANCIAL_PLANNING,
  MODULE_HUMAN_RESOURCES,
  MODULE_IT_OPERATIONS,
  MODULE_PERFORMANCE,
  MODULE_PROJECTS,
  MODULE_REPORTS,
  MODULE_REPORTS_ANALYTICS,
  MODULE_RESOURCE_PLANNING,
  MODULE_SYSTEM_ADMINISTRATION,
  MODULE_TIMESHEETS,
  MODULE_WORKLOAD,
  MODULE_PLANNING_BOARD,
  MODULE_CALENDAR,
  MODULE_TICKETS,
  SPECIAL_ALLOCATE_IT_IPS,
  SPECIAL_APPROVE_PROJECTS,
  SPECIAL_APPROVE_TIMESHEETS,
  SPECIAL_ARCHIVE_PROJECTS,
  SPECIAL_ASSIGN_IT_ASSETS,
  SPECIAL_CREATE_PROJECTS,
  SPECIAL_DELETE_PROJECTS,
  SPECIAL_EDIT_PROJECTS,
  SPECIAL_EXPORT_REPORTS,
  SPECIAL_IMPORT_TIMESHEETS,
  SPECIAL_MANAGE_COMPANY_SETTINGS,
  SPECIAL_MANAGE_CONTACTS,
  SPECIAL_MANAGE_CUSTOMERS,
  SPECIAL_MANAGE_IT_ASSETS,
  SPECIAL_MANAGE_IT_NETWORKS,
  SPECIAL_MANAGE_IT_SETTINGS,
  SPECIAL_MANAGE_IT_DATA_IMPORTS,
  SPECIAL_MANAGE_IT_SOFTWARE,
  SPECIAL_OVERRIDE_IT_ASSET_NUMBER,
  SPECIAL_MANAGE_PROJECT_SETTINGS,
  SPECIAL_MANAGE_RESOURCE_SHIFTS,
  SPECIAL_ASSIGN_RESOURCE_SHIFTS,
  SPECIAL_MANAGE_TEAMS,
  SPECIAL_MANAGE_USERS,
  SPECIAL_RETURN_CUSTOMER_ASSETS,
  SPECIAL_VIEW_IT_OPERATIONS,
  SPECIAL_VIEW_IT_REPORTS,
  SPECIAL_VIEW_REPORTS,
  SPECIAL_VIEW_RESOURCE_PLANNING,
  SPECIAL_MANAGE_PROJECT_TEMPLATES,
  SPECIAL_REVISE_ESTIMATES,
  SPECIAL_APPROVE_BASELINES,
  SPECIAL_REOPEN_PROJECTS,
  SPECIAL_MANAGE_STRATEGY,
  SPECIAL_APPROVE_STRATEGY,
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
  SPECIAL_EXPORT_SALES_OPPORTUNITIES,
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
  type ModuleKey,
  type SpecialPermissionKey,
} from '../config/accessControl';
export const ROLES = {
  ADMIN: 'Admin',
  MANAGING_DIRECTOR: 'Managing Director',
  DIRECTOR_OF_ENGINEERING: 'Director of Engineering',
  DIRECTOR_OF_SALES: 'Director of Sales',
  DIRECTOR_OF_HR: 'Director of HR',
  DIRECTOR_OF_ACCOUNTS: 'Director of Accounts',
  DIRECTOR_OF_IT: 'Director of IT',
  DIRECTOR: 'Director',
  ENGINEERING_MANAGER: 'Engineering Manager',
  PROJECT_MANAGER: 'Project Manager',
  DESIGN_LEADER: 'Design Leader',
  SENIOR_DESIGNER: 'Senior Designer',
  DESIGNER: 'Designer',
  JUNIOR_DESIGNER: 'Junior Designer',
  SURFACER: 'Surfacer',
  READ_ONLY: 'Read Only',
  PLANNING_BOARD: 'Planning Board',
  HR: 'HR',
  OFFICE_ADMINISTRATOR: 'Office Administrator',
} as const;

/** Executive / leadership tier (MD + Directors) — company-wide oversight. */
export const EXECUTIVE_ROLES: readonly string[] = [
  ROLES.MANAGING_DIRECTOR,
  ROLES.DIRECTOR_OF_ENGINEERING,
  ROLES.DIRECTOR_OF_SALES,
  ROLES.DIRECTOR_OF_HR,
  ROLES.DIRECTOR_OF_ACCOUNTS,
  ROLES.DIRECTOR_OF_IT,
  ROLES.DIRECTOR,
];

export function isExecutiveRole(roleName: string): boolean {
  return EXECUTIVE_ROLES.includes(normalizeRoleName(roleName));
}

export type DashboardRoleGroup =
  | 'admin'
  | 'engineering_manager'
  | 'design_leader'
  | 'staff'
  | 'read_only'
  | 'planning_board';

export interface MainNavItem {
  label: string;
  path: string;
  icon: SvgIconComponent;
  module: ModuleKey;
  children?: Array<{ label: string; path: string }>;
  activePaths?: string[];
}

export interface AccessContext {
  role_name: string;
  resolved_modules?: string[];
  resolved_special_permissions?: string[];
  requires_timesheet?: boolean;
  can_enter_own_timesheet?: boolean;
  can_view_organization_chart?: boolean;
}

// Executive tier: every business module except System Administration (Admin/IT).
const EXECUTIVE_MODULES: ModuleKey[] = ALL_MODULES.filter(
  (module) => module !== MODULE_SYSTEM_ADMINISTRATION,
);

const DEFAULT_MODULES_BY_ROLE: Record<string, ModuleKey[]> = {
  [ROLES.ADMIN]: [...ALL_MODULES],
  [ROLES.MANAGING_DIRECTOR]: EXECUTIVE_MODULES,
  [ROLES.DIRECTOR_OF_ENGINEERING]: EXECUTIVE_MODULES,
  [ROLES.DIRECTOR_OF_SALES]: EXECUTIVE_MODULES,
  [ROLES.DIRECTOR_OF_HR]: EXECUTIVE_MODULES,
  [ROLES.DIRECTOR_OF_ACCOUNTS]: EXECUTIVE_MODULES,
  [ROLES.DIRECTOR_OF_IT]: EXECUTIVE_MODULES,
  [ROLES.DIRECTOR]: EXECUTIVE_MODULES,
  [ROLES.ENGINEERING_MANAGER]: [
    MODULE_DASHBOARD,
    MODULE_PROJECTS,
    MODULE_ARCHIVED_PROJECTS,
    MODULE_TIMESHEETS,
    MODULE_WORKLOAD,
    MODULE_RESOURCE_PLANNING,
    MODULE_REPORTS,
    MODULE_FINANCIAL_PLANNING,
    MODULE_REPORTS_ANALYTICS,
    MODULE_CALENDAR,
    MODULE_PERFORMANCE,
  ],
  [ROLES.DESIGN_LEADER]: [
    MODULE_DASHBOARD,
    MODULE_PROJECTS,
    MODULE_ARCHIVED_PROJECTS,
    MODULE_TIMESHEETS,
    MODULE_WORKLOAD,
    MODULE_REPORTS_ANALYTICS,
    MODULE_CALENDAR,
    MODULE_PERFORMANCE,
  ],
  [ROLES.DESIGNER]: [MODULE_DASHBOARD, MODULE_PROJECTS, MODULE_TIMESHEETS, MODULE_PERFORMANCE],
  [ROLES.SENIOR_DESIGNER]: [MODULE_DASHBOARD, MODULE_PROJECTS, MODULE_TIMESHEETS, MODULE_PERFORMANCE],
  [ROLES.JUNIOR_DESIGNER]: [MODULE_DASHBOARD, MODULE_PROJECTS, MODULE_TIMESHEETS, MODULE_PERFORMANCE],
  [ROLES.SURFACER]: [MODULE_DASHBOARD, MODULE_PROJECTS, MODULE_TIMESHEETS, MODULE_PERFORMANCE],
  [ROLES.READ_ONLY]: [MODULE_DASHBOARD, MODULE_PROJECTS, MODULE_REPORTS_ANALYTICS, MODULE_PERFORMANCE],
  [ROLES.PLANNING_BOARD]: [MODULE_PLANNING_BOARD],
  [ROLES.HR]: [
    MODULE_DASHBOARD,
    MODULE_HUMAN_RESOURCES,
    MODULE_TIMESHEETS,
    MODULE_REPORTS_ANALYTICS,
    MODULE_PERFORMANCE,
  ],
  [ROLES.OFFICE_ADMINISTRATOR]: [
    MODULE_DASHBOARD,
    MODULE_HUMAN_RESOURCES,
    MODULE_TIMESHEETS,
    MODULE_REPORTS_ANALYTICS,
    MODULE_PERFORMANCE,
  ],
};

// Fallback specials (pre-/me only). The backend supplies the full executive set
// (approvals + financial-field visibility) via resolved_special_permissions.
const EXECUTIVE_SPECIALS: SpecialPermissionKey[] = [
  SPECIAL_APPROVE_PROJECTS,
  SPECIAL_VIEW_REPORTS,
  SPECIAL_EXPORT_REPORTS,
  SPECIAL_VIEW_RESOURCE_PLANNING,
  SPECIAL_MANAGE_RESOURCE_SHIFTS,
  SPECIAL_ASSIGN_RESOURCE_SHIFTS,
  SPECIAL_MANAGE_STRATEGY,
  SPECIAL_APPROVE_STRATEGY,
];

const DEFAULT_SPECIAL_BY_ROLE: Record<string, SpecialPermissionKey[]> = {
  [ROLES.ADMIN]: [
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
    SPECIAL_MANAGE_RESOURCE_SHIFTS,
    SPECIAL_ASSIGN_RESOURCE_SHIFTS,
  ],
  [ROLES.MANAGING_DIRECTOR]: [...EXECUTIVE_SPECIALS, SPECIAL_VIEW_SALES_PROFILE, SPECIAL_VIEW_SALES_CONTACTS],
  [ROLES.DIRECTOR_OF_ENGINEERING]: EXECUTIVE_SPECIALS,
  [ROLES.DIRECTOR_OF_SALES]: [
    ...EXECUTIVE_SPECIALS,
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
    SPECIAL_EXPORT_SALES_OPPORTUNITIES,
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
  ],
  [ROLES.DIRECTOR_OF_HR]: EXECUTIVE_SPECIALS,
  [ROLES.DIRECTOR_OF_ACCOUNTS]: EXECUTIVE_SPECIALS,
  [ROLES.DIRECTOR_OF_IT]: EXECUTIVE_SPECIALS,
  [ROLES.DIRECTOR]: EXECUTIVE_SPECIALS,
  [ROLES.ENGINEERING_MANAGER]: [
    SPECIAL_CREATE_PROJECTS,
    SPECIAL_EDIT_PROJECTS,
    SPECIAL_ARCHIVE_PROJECTS,
    SPECIAL_APPROVE_PROJECTS,
    SPECIAL_APPROVE_TIMESHEETS,
    SPECIAL_EXPORT_REPORTS,
    SPECIAL_VIEW_REPORTS,
    SPECIAL_VIEW_RESOURCE_PLANNING,
    SPECIAL_ASSIGN_RESOURCE_SHIFTS,
    SPECIAL_MANAGE_PROJECT_TEMPLATES,
    SPECIAL_REVISE_ESTIMATES,
    SPECIAL_APPROVE_BASELINES,
    SPECIAL_REOPEN_PROJECTS,
    SPECIAL_MANAGE_STRATEGY,
  ],
  [ROLES.DESIGN_LEADER]: [
    SPECIAL_CREATE_PROJECTS,
    SPECIAL_EDIT_PROJECTS,
    SPECIAL_ARCHIVE_PROJECTS,
    SPECIAL_APPROVE_TIMESHEETS,
    SPECIAL_VIEW_REPORTS,
    SPECIAL_EXPORT_REPORTS,
    SPECIAL_REVISE_ESTIMATES,
  ],
  [ROLES.SENIOR_DESIGNER]: [SPECIAL_CREATE_PROJECTS, SPECIAL_EDIT_PROJECTS],
  [ROLES.READ_ONLY]: [],
  [ROLES.PLANNING_BOARD]: [],
  [ROLES.HR]: [SPECIAL_VIEW_REPORTS, SPECIAL_EXPORT_REPORTS],
  [ROLES.OFFICE_ADMINISTRATOR]: [SPECIAL_VIEW_REPORTS, SPECIAL_EXPORT_REPORTS],
};

const NAV_MODULE_CONFIG: Array<{
  module: ModuleKey;
  label: string | ((ctx: AccessContext) => string);
  path: string;
  icon: SvgIconComponent;
  visible?: (ctx: AccessContext) => boolean;
}> = [
  { module: MODULE_DASHBOARD, label: 'Dashboard', path: '/dashboard', icon: DashboardRoundedIcon },
  {
    module: MODULE_PROJECTS,
    label: (ctx) => (getDashboardRoleGroup(ctx.role_name) === 'staff' ? 'My Projects' : 'Projects'),
    path: '/projects',
    icon: FolderRoundedIcon,
  },
  // Archived projects intentionally omitted from Engineering Operations primary nav
  // (Ops/EM: not a day-to-day strip item). Reach via Projects filters or Admin → Archived Records.
  { module: MODULE_TIMESHEETS, label: 'Timesheets', path: '/timesheets', icon: ScheduleRoundedIcon },
  { module: MODULE_DASHBOARD, label: 'Assistant', path: '/assistant', icon: SmartToyRoundedIcon },
];

type SectionNavConfigItem = {
  module: ModuleKey;
  label: string | ((ctx: AccessContext) => string);
  path: string;
  icon: SvgIconComponent;
  visible?: (ctx: AccessContext) => boolean;
  children?: Array<{ label: string; path: string }>;
  /** Pathnames (and their sub-paths) that highlight this item regardless of query string. */
  activePaths?: string[];
};

// Operations: cross-functional business planning, finance, and reporting.
const OPERATIONS_SECTION_NAV: SectionNavConfigItem[] = [
  {
    module: MODULE_FINANCIAL_PLANNING,
    label: 'Finance',
    path: '/finance',
    icon: AccountBalanceRoundedIcon,
  },
  {
    module: MODULE_REPORTS_ANALYTICS,
    label: 'Analytics',
    path: '/analytics',
    icon: InsightsRoundedIcon,
    activePaths: ['/analytics', '/reports'],
  },
  // Same entry for a reports-only grant. buildSectionNavItems keeps the first path it sees.
  {
    module: MODULE_REPORTS,
    label: 'Analytics',
    path: '/analytics',
    icon: InsightsRoundedIcon,
    activePaths: ['/analytics', '/reports'],
  },
  {
    module: MODULE_DASHBOARD,
    label: 'Predictive Intelligence',
    path: '/predictive',
    icon: TimelineRoundedIcon,
    visible: (ctx: AccessContext) => canViewReports(ctx),
  },
  {
    module: MODULE_DASHBOARD,
    label: 'Management Cockpit',
    path: '/management',
    icon: FactCheckRoundedIcon,
    visible: (ctx: AccessContext) => canViewReports(ctx),
  },
];

// Human Resources: people operations — HR workspace, performance, org chart, help desk.
const HR_SECTION_NAV: SectionNavConfigItem[] = [
  {
    module: MODULE_HUMAN_RESOURCES,
    label: 'HR',
    path: '/hr',
    icon: GroupsRoundedIcon,
    activePaths: [
      '/hr',
      '/hr/onboarding',
      '/hr/training',
      '/hr/exit-process',
      '/hr/past-employees',
      '/hr/process-audit',
    ],
  },
  {
    module: MODULE_PERFORMANCE,
    label: 'Performance',
    path: '/performance',
    icon: BadgeRoundedIcon,
  },
  {
    module: MODULE_DASHBOARD,
    label: 'Engineering Skills',
    path: '/skills',
    icon: PsychologyRoundedIcon,
  },
  {
    module: MODULE_DASHBOARD,
    label: 'Organization Chart',
    path: '/organization',
    icon: AccountTreeRoundedIcon,
    visible: (ctx: AccessContext) => canViewOrganizationChart(ctx),
  },
  {
    module: MODULE_TICKETS,
    label: 'Help Desk',
    path: '/help-desk',
    icon: SupportAgentRoundedIcon,
  },
];

// IT lists business areas only. Views of an area (asset types, statuses, software tabs,
// admin pages) are in-page tabs — see components/it/itAreaTabConfig.ts.
const IT_SECTION_NAV: SectionNavConfigItem[] = [
  {
    module: MODULE_IT_OPERATIONS,
    label: 'IT Dashboard',
    path: '/it',
    icon: DevicesOtherRoundedIcon,
  },
  {
    module: MODULE_IT_OPERATIONS,
    label: 'Assets & Inventory',
    path: '/it/assets',
    icon: InventoryRoundedIcon,
    activePaths: [
      '/it/assets',
      '/it/inventory',
      '/it/virtual-seats',
      '/it/allocation',
      '/it/workstation-packages',
      '/it/maintenance',
      '/it/returned-assets',
      '/it/accounts',
    ],
  },
  {
    module: MODULE_IT_OPERATIONS,
    label: 'Requests',
    path: '/it/requests',
    icon: SupportAgentRoundedIcon,
    activePaths: ['/it/requests'],
  },
  {
    module: MODULE_IT_OPERATIONS,
    label: 'Software & Licenses',
    path: '/it/software',
    icon: AppsRoundedIcon,
    activePaths: ['/it/software'],
    visible: (ctx: AccessContext) =>
      userHasSpecial(ctx, SPECIAL_MANAGE_IT_SOFTWARE) || canViewItOperations(ctx),
  },
  {
    module: MODULE_IT_OPERATIONS,
    label: 'Reports',
    path: '/it/reports',
    icon: AssessmentRoundedIcon,
    activePaths: ['/it/reports'],
    visible: (ctx: AccessContext) =>
      userHasSpecial(ctx, SPECIAL_VIEW_IT_REPORTS) || canViewItOperations(ctx),
  },
  {
    module: MODULE_IT_OPERATIONS,
    label: 'Administration',
    path: '/it/settings',
    icon: SettingsRoundedIcon,
    activePaths: ['/it/settings', '/it/master-data', '/it/data-import', '/it/networks', '/it/computers'],
    visible: (ctx: AccessContext) =>
      canManageItSettings(ctx) || canManageItDataImports(ctx) || canViewItOperations(ctx),
  },
];
export const FUTURE_MODULE_PLACEHOLDERS = [
  { label: 'Customer Portal', path: '/future/customer-portal' },
  { label: 'Procurement', path: '/future/procurement' },
  { label: 'Knowledge Base', path: '/future/knowledge-base' },
  { label: 'Document Management', path: '/future/document-management' },
] as const;

function normalizeRoleName(roleName: string): string {
  if (roleName === ROLES.PROJECT_MANAGER) {
    return ROLES.ENGINEERING_MANAGER;
  }
  return roleName;
}

export function hasRole(roleName: string, ...roles: string[]): boolean {
  const normalized = normalizeRoleName(roleName);
  return roles.some((role) => normalizeRoleName(role) === normalized);
}

export function accessContextFromUser(user: CurrentUser | null | undefined): AccessContext {
  return {
    role_name: user?.role_name ?? '',
    resolved_modules: user?.resolved_modules ?? user?.module_access,
    resolved_special_permissions: user?.resolved_special_permissions ?? user?.special_permissions,
    requires_timesheet: user?.requires_timesheet,
    can_enter_own_timesheet: user?.can_enter_own_timesheet,
    can_view_organization_chart: user?.can_view_organization_chart,
  };
}

export function toAccessContext(roleNameOrContext: string | AccessContext): AccessContext {
  if (typeof roleNameOrContext === 'string') {
    return { role_name: roleNameOrContext };
  }
  return roleNameOrContext;
}

export function defaultModulesForRole(roleName: string): ModuleKey[] {
  const normalized = normalizeRoleName(roleName);
  const base = DEFAULT_MODULES_BY_ROLE[normalized] ?? DEFAULT_MODULES_BY_ROLE[ROLES.DESIGNER];
  // Help Desk is company-wide — every user can raise a ticket.
  if (!base.includes(MODULE_TICKETS)) {
    return [...base, MODULE_TICKETS];
  }
  return base;
}

export function defaultSpecialPermissionsForRole(roleName: string): SpecialPermissionKey[] {
  const normalized = normalizeRoleName(roleName);
  return DEFAULT_SPECIAL_BY_ROLE[normalized] ?? [];
}

export function resolveModules(ctx: AccessContext): ModuleKey[] {
  if (normalizeRoleName(ctx.role_name) === ROLES.ADMIN) {
    return [...ALL_MODULES];
  }
  let modules: ModuleKey[];
  if (ctx.resolved_modules?.length) {
    modules = ctx.resolved_modules.filter((module): module is ModuleKey =>
      ALL_MODULES.includes(module as ModuleKey),
    );
  } else {
    modules = defaultModulesForRole(ctx.role_name);
  }
  // Performance previously gated by Dashboard — keep nav parity for stale tokens.
  if (modules.includes(MODULE_DASHBOARD) && !modules.includes(MODULE_PERFORMANCE)) {
    modules = [...modules, MODULE_PERFORMANCE];
  }
  // Help Desk is company-wide — surface it for every user (incl. stale tokens).
  if (!modules.includes(MODULE_TICKETS)) {
    modules = [...modules, MODULE_TICKETS];
  }
  return modules;
}

export function resolveSpecialPermissions(ctx: AccessContext): SpecialPermissionKey[] {
  if (normalizeRoleName(ctx.role_name) === ROLES.ADMIN) {
    return [...ALL_SPECIAL_PERMISSIONS];
  }
  const roleDefaults = defaultSpecialPermissionsForRole(ctx.role_name);
  const base: SpecialPermissionKey[] =
    ctx.resolved_special_permissions != null
      ? (ctx.resolved_special_permissions.filter((permission): permission is SpecialPermissionKey =>
          Boolean(permission),
        ) as SpecialPermissionKey[])
      : roleDefaults;
  // Parity with backend resolve_user_special_permissions: merge RP shift specials
  // from role defaults so stale saved specials / cached /me still allow assign.
  const merged = new Set(base);
  for (const perm of [
    SPECIAL_VIEW_RESOURCE_PLANNING,
    SPECIAL_ASSIGN_RESOURCE_SHIFTS,
    SPECIAL_MANAGE_RESOURCE_SHIFTS,
    SPECIAL_MANAGE_PROJECT_TEMPLATES,
    SPECIAL_REVISE_ESTIMATES,
    SPECIAL_APPROVE_BASELINES,
    SPECIAL_REOPEN_PROJECTS,
    SPECIAL_MANAGE_STRATEGY,
    SPECIAL_APPROVE_STRATEGY,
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
    SPECIAL_EXPORT_SALES_OPPORTUNITIES,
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
  ] as const) {
    if (roleDefaults.includes(perm)) merged.add(perm);
  }
  return [...merged];
}

export function userHasModule(ctx: AccessContext, module: ModuleKey): boolean {
  return resolveModules(ctx).includes(module);
}

export function userHasSpecial(ctx: AccessContext, permission: SpecialPermissionKey): boolean {
  return resolveSpecialPermissions(ctx).includes(permission);
}

export function getDashboardRoleGroup(roleName: string): DashboardRoleGroup {
  const normalized = normalizeRoleName(roleName);
  if (normalized === ROLES.ADMIN) return 'admin';
  // Executive tier gets the company-wide management dashboard (no admin-only calls).
  if (isExecutiveRole(normalized)) return 'engineering_manager';
  if (normalized === ROLES.ENGINEERING_MANAGER) return 'engineering_manager';
  if (normalized === ROLES.DESIGN_LEADER) return 'design_leader';
  if (normalized === ROLES.READ_ONLY) return 'read_only';
  if (normalized === ROLES.PLANNING_BOARD) return 'planning_board';
  return 'staff';
}

export function isAdminRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.ADMIN);
}

export function isEngineeringManagerRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.ENGINEERING_MANAGER);
}

export function isDesignLeaderRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.DESIGN_LEADER);
}

/** Org chart module: only when /me says so (Admin, EM, or team leaders). */
export function canViewOrganizationChart(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  if (typeof ctx.can_view_organization_chart === 'boolean') {
    return ctx.can_view_organization_chart;
  }
  // Fallback before /me loads — never expose to Design Leader without the flag.
  return (
    isAdminRole(ctx.role_name) ||
    isEngineeringManagerRole(ctx.role_name) ||
    isExecutiveRole(ctx.role_name)
  );
}

export function isProjectStaffRole(roleName: string): boolean {
  return (PROJECT_STAFF_ROLES as readonly string[]).includes(normalizeRoleName(roleName));
}

export function isSurfacerRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.SURFACER);
}

export function isReadOnlyRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.READ_ONLY);
}

export function isPlanningBoardRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.PLANNING_BOARD);
}

export function getDefaultLandingPath(roleName: string | null | undefined): string {
  if (roleName && isPlanningBoardRole(roleName)) {
    return '/planning-board';
  }
  return '/dashboard';
}

export function isOperationalManagerRole(roleName: string): boolean {
  return hasRole(roleName, ROLES.ADMIN, ROLES.ENGINEERING_MANAGER);
}

export const PROJECT_STAFF_ROLES = [
  ROLES.SENIOR_DESIGNER,
  ROLES.DESIGNER,
  ROLES.JUNIOR_DESIGNER,
  ROLES.SURFACER,
] as const;

export function canSubmitTimesheet(
  status: string,
  ownerId: string,
  currentUserId: string,
  roleName: string,
): boolean {
  if (status !== 'draft') return false;
  if (ownerId === currentUserId) return true;
  return isOperationalManagerRole(roleName);
}

export function canApproveTimesheet(status: string, roleNameOrContext: string | AccessContext): boolean {
  if (status !== 'submitted') return false;
  const ctx = toAccessContext(roleNameOrContext);
  if (userHasSpecial(ctx, SPECIAL_APPROVE_TIMESHEETS)) return true;
  return isOperationalManagerRole(ctx.role_name) || isDesignLeaderRole(ctx.role_name);
}

export function canRejectTimesheet(status: string, roleNameOrContext: string | AccessContext): boolean {
  return canApproveTimesheet(status, roleNameOrContext);
}

/**
 * Whether the user can view other people's timesheets (team/all overview).
 * Admins always can; managers/leaders with approve permission can view teams they oversee.
 * HR / Office Administrator get all-teams read-only overview for completion chasing.
 */
export function canViewAllTimesheets(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  if (isAdminRole(ctx.role_name)) return true;
  if (hasRole(ctx.role_name, ROLES.HR, ROLES.OFFICE_ADMINISTRATOR)) return true;
  if (userHasSpecial(ctx, SPECIAL_APPROVE_TIMESHEETS)) return true;
  return isOperationalManagerRole(ctx.role_name) || isDesignLeaderRole(ctx.role_name);
}

/**
 * Whether the user should get the personal timesheet-entry form.
 * Driven by server policy (Admin/HR/Planning Board/Read Only never fill).
 * EM may optionally log; designers/Design Leaders fill when can_enter_own_timesheet is true.
 */
export function canEnterOwnTimesheet(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  // Role exemption wins over a stale /me flag (HR / Office Admin never fill).
  if (hasRole(ctx.role_name, ROLES.HR, ROLES.OFFICE_ADMINISTRATOR)) {
    return false;
  }
  if (typeof ctx.can_enter_own_timesheet === 'boolean') {
    return ctx.can_enter_own_timesheet;
  }
  // Fallback before /me is enriched: never Admin / Planning Board / Read Only.
  if (isAdminRole(ctx.role_name) || isReadOnlyRole(ctx.role_name) || isPlanningBoardRole(ctx.role_name)) {
    return false;
  }
  return true;
}

export function userRequiresTimesheet(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  if (typeof ctx.requires_timesheet === 'boolean') {
    return ctx.requires_timesheet;
  }
  return (
    isDesignLeaderRole(ctx.role_name) ||
    isProjectStaffRole(ctx.role_name) ||
    isSurfacerRole(ctx.role_name)
  );
}

export function canReturnToDraft(
  status: string,
  ownerId: string,
  currentUserId: string,
  roleName: string,
): boolean {
  if (status === 'rejected' && ownerId === currentUserId) return true;
  if (status === 'submitted') {
    return isOperationalManagerRole(roleName) || isDesignLeaderRole(roleName);
  }
  return false;
}

export function canImportHistoricalProjects(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return isAdminRole(ctx.role_name);
}

export function canImportHistoricalTimesheets(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return isAdminRole(ctx.role_name);
}

export function canAccessAdministration(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasModule(ctx, MODULE_SYSTEM_ADMINISTRATION) && isAdminRole(ctx.role_name);
}

export function canManageUsers(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_USERS);
}

export function canCreateCustomer(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_CUSTOMERS);
}

export function canDeleteRecords(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return isAdminRole(ctx.role_name);
}

export function canViewDeletedProjects(roleNameOrContext: string | AccessContext): boolean {
  return canAccessAdministration(roleNameOrContext);
}

export function canCreateProject(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasModule(ctx, MODULE_PROJECTS) && userHasSpecial(ctx, SPECIAL_CREATE_PROJECTS);
}

export function canArchiveProject(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_ARCHIVE_PROJECTS);
}

export function canDeleteProject(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_DELETE_PROJECTS);
}

export function canSoftDeleteProject(roleNameOrContext: string | AccessContext): boolean {
  return canDeleteProject(roleNameOrContext);
}

export function canEditProject(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasModule(ctx, MODULE_PROJECTS) && userHasSpecial(ctx, SPECIAL_EDIT_PROJECTS);
}

export function canManageProjectSettings(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_PROJECT_SETTINGS);
}

export function canManageProjectTemplates(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_MANAGE_PROJECT_TEMPLATES);
}

export function canReviseEstimates(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_REVISE_ESTIMATES);
}

export function canApproveBaselines(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_APPROVE_BASELINES);
}

export function canReopenProjects(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_REOPEN_PROJECTS);
}

export function canManageStrategy(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_STRATEGY) || userHasSpecial(ctx, SPECIAL_APPROVE_STRATEGY);
}

export function canApproveStrategy(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_APPROVE_STRATEGY);
}

export function canViewReports(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  if (isReadOnlyRole(ctx.role_name) || isPlanningBoardRole(ctx.role_name)) return true;
  return (
    userHasModule(ctx, MODULE_REPORTS) ||
    userHasModule(ctx, MODULE_REPORTS_ANALYTICS) ||
    userHasSpecial(ctx, SPECIAL_VIEW_REPORTS)
  );
}

export function canExportReports(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_EXPORT_REPORTS);
}

export function canViewWorkload(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  if (isPlanningBoardRole(ctx.role_name)) return true;
  return userHasModule(ctx, MODULE_WORKLOAD);
}

export function canViewResourcePlanning(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  if (isPlanningBoardRole(ctx.role_name)) return true;
  return (
    userHasModule(ctx, MODULE_RESOURCE_PLANNING) ||
    userHasSpecial(ctx, SPECIAL_VIEW_RESOURCE_PLANNING)
  );
}

export function canManageResourceShifts(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_RESOURCE_SHIFTS);
}

export function canAssignResourceShifts(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return (
    userHasSpecial(ctx, SPECIAL_ASSIGN_RESOURCE_SHIFTS) ||
    userHasSpecial(ctx, SPECIAL_MANAGE_RESOURCE_SHIFTS)
  );
}

export function canViewArchivedProjects(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasModule(ctx, MODULE_ARCHIVED_PROJECTS);
}

export function canManageCompanySettings(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_COMPANY_SETTINGS);
}

export function canViewItOperations(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasModule(ctx, MODULE_IT_OPERATIONS) || userHasSpecial(ctx, SPECIAL_VIEW_IT_OPERATIONS);
}

export function canManageItAssets(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_IT_ASSETS);
}

export function canAssignItAssets(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_ASSIGN_IT_ASSETS);
}

export function canReturnCustomerAssets(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_RETURN_CUSTOMER_ASSETS);
}

export function canManageItNetworks(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_IT_NETWORKS);
}

export function canAllocateItIps(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_ALLOCATE_IT_IPS);
}

export function canManageItSettings(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_IT_SETTINGS);
}

export function canOverrideItAssetNumber(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return (
    userHasSpecial(ctx, SPECIAL_OVERRIDE_IT_ASSET_NUMBER) ||
    userHasSpecial(ctx, SPECIAL_MANAGE_IT_SETTINGS)
  );
}

export function canManageItDataImports(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_IT_DATA_IMPORTS);
}

export function canManageItSoftware(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return userHasSpecial(ctx, SPECIAL_MANAGE_IT_SOFTWARE);
}

export function canViewSalesProfile(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_VIEW_SALES_PROFILE);
}

export function canExportSalesOpportunities(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_EXPORT_SALES_OPPORTUNITIES);
}

export function canCreateSalesProfile(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CREATE_SALES_PROFILE);
}

export function canEditSalesProfile(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_EDIT_SALES_PROFILE);
}

export function canAssignSalesOwner(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_ASSIGN_SALES_OWNER);
}

export function canChangeSalesAccountType(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CHANGE_SALES_ACCOUNT_TYPE);
}

export function canChangeSalesRelationshipStatus(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS);
}

export function canChangeSalesPriority(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CHANGE_SALES_PRIORITY);
}

export function canConfigureSalesLookups(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CONFIGURE_SALES_LOOKUPS);
}

export function canChangeSalesQualification(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CHANGE_SALES_QUALIFICATION);
}

export function canChangeSalesResearch(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CHANGE_SALES_RESEARCH);
}

export function canEditSalesIntelligence(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_EDIT_SALES_INTELLIGENCE);
}

export function canAddSalesNote(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_ADD_SALES_NOTE);
}

export function canCreateSalesActivity(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CREATE_SALES_ACTIVITY);
}

export function canUpdateSalesActivity(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_UPDATE_SALES_ACTIVITY);
}

export function canSaveSalesView(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_SAVE_SALES_VIEW);
}

export function canManageSharedSalesViews(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_MANAGE_SHARED_SALES_VIEWS);
}

export function canViewSalesPortfolio(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_VIEW_SALES_PORTFOLIO);
}

export function canPreviewSalesAllocation(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_PREVIEW_SALES_ALLOCATION);
}

export function canExecuteSalesAllocation(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_EXECUTE_SALES_ALLOCATION);
}

export function canSetSalesAllocationTarget(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_SET_SALES_ALLOCATION_TARGET);
}

export function canViewSalesContacts(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_VIEW_SALES_CONTACTS);
}

export function canCreateSalesContact(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_CREATE_SALES_CONTACT);
}

export function canEditSalesContact(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_EDIT_SALES_CONTACT);
}

export function canAssignSalesContactOwner(roleNameOrContext: string | AccessContext): boolean {
  return userHasSpecial(toAccessContext(roleNameOrContext), SPECIAL_ASSIGN_SALES_CONTACT_OWNER);
}

export type WorkforceViewId = 'workload' | 'planning' | 'calendar';

export const WORKFORCE_PATHS = ['/workforce', '/workload', '/resource-planning', '/calendar'] as const;

export function listWorkforceViews(
  roleNameOrContext: string | AccessContext,
): Array<{ id: WorkforceViewId; label: string; path: string }> {
  const ctx = toAccessContext(roleNameOrContext);
  const views: Array<{ id: WorkforceViewId; label: string; path: string }> = [];
  if (canViewWorkload(ctx)) {
    views.push({ id: 'workload', label: 'Workload', path: '/workload' });
  }
  if (canViewResourcePlanning(ctx)) {
    views.push({ id: 'planning', label: 'Resource Planning', path: '/resource-planning' });
  }
  if (userHasModule(ctx, MODULE_CALENDAR)) {
    views.push({ id: 'calendar', label: 'Calendar', path: '/calendar' });
  }
  return views;
}

/** Workload when granted; otherwise the first remaining workforce view. */
export function workforceDefaultPath(roleNameOrContext: string | AccessContext): string {
  return listWorkforceViews(roleNameOrContext)[0]?.path ?? '/dashboard';
}

export function getMainNavItems(roleNameOrContext: string | AccessContext): MainNavItem[] {
  const ctx = toAccessContext(roleNameOrContext);
  if (isPlanningBoardRole(ctx.role_name)) {
    return [
      {
        module: MODULE_PLANNING_BOARD,
        path: '/planning-board',
        icon: FolderRoundedIcon,
        label: 'Projects',
      },
      {
        module: MODULE_TICKETS,
        path: '/help-desk',
        icon: SupportAgentRoundedIcon,
        label: 'Help Desk',
      },
    ];
  }
  const modules = new Set(resolveModules(ctx));

  const items: MainNavItem[] = NAV_MODULE_CONFIG.filter((item) => modules.has(item.module))
    .filter((item) => !item.visible || item.visible(ctx))
    .map((item) => ({
    module: item.module,
    path: item.path,
    icon: item.icon,
    label: typeof item.label === 'function' ? item.label(ctx) : item.label,
  }));

  const workforceViews = listWorkforceViews(ctx).filter((view) => {
    if (view.id === 'workload') return modules.has(MODULE_WORKLOAD);
    if (view.id === 'planning') {
      return (
        modules.has(MODULE_RESOURCE_PLANNING) ||
        userHasSpecial(ctx, SPECIAL_VIEW_RESOURCE_PLANNING)
      );
    }
    return modules.has(MODULE_CALENDAR);
  });
  if (workforceViews.length > 0) {
    const timesheetIndex = items.findIndex((item) => item.path === '/timesheets');
    const landing = workforceViews.find((view) => view.id === 'workload') ?? workforceViews[0];
    items.splice(timesheetIndex >= 0 ? timesheetIndex + 1 : items.length, 0, {
      module: landing.id === 'workload'
        ? MODULE_WORKLOAD
        : landing.id === 'planning'
          ? MODULE_RESOURCE_PLANNING
          : MODULE_CALENDAR,
      path: '/workforce',
      icon: GroupsRoundedIcon,
      label: 'Workforce',
      activePaths: [...WORKFORCE_PATHS],
    });
  }
  return items;
}

export type SalesWorkspaceView = { id: string; label: string; path: string };

/** Sales views already allowed by the existing sales specials. */
export function listSalesWorkspaceViews(
  roleNameOrContext: string | AccessContext,
): SalesWorkspaceView[] {
  const ctx = toAccessContext(roleNameOrContext);
  if (!canViewSalesProfile(ctx)) return [];
  return [{ id: 'accounts', label: 'Customers', path: '/sales/customers' }];
}

const SALES_NAV_ICONS: Record<string, SvgIconComponent> = {
  accounts: BusinessRoundedIcon,
  pipeline: TimelineRoundedIcon,
  contacts: GroupsRoundedIcon,
  portfolio: AccountTreeRoundedIcon,
  queue: FactCheckRoundedIcon,
};

/** One sidebar link per Sales view, so Pipeline is reachable without the accounts-page header. */
export function getSalesNavItems(roleNameOrContext: string | AccessContext): MainNavItem[] {
  return listSalesWorkspaceViews(roleNameOrContext).map((view) => ({
    module: MODULE_DASHBOARD,
    path: view.path,
    icon: SALES_NAV_ICONS[view.id] ?? BusinessRoundedIcon,
    label: view.label,
    activePaths: [view.path],
  }));
}

function buildSectionNavItems(
  ctx: AccessContext,
  config: SectionNavConfigItem[],
): MainNavItem[] {
  if (isPlanningBoardRole(ctx.role_name)) {
    return [];
  }
  const modules = new Set(resolveModules(ctx));
  const items: MainNavItem[] = [];
  const seenPaths = new Set<string>();

  for (const item of config) {
    if (!modules.has(item.module)) continue;
    if (item.visible && !item.visible(ctx)) continue;
    if (seenPaths.has(item.path)) continue;
    seenPaths.add(item.path);
    items.push({
      module: item.module,
      path: item.path,
      icon: item.icon,
      label: typeof item.label === 'function' ? item.label(ctx) : item.label,
      children: item.children,
      activePaths: item.activePaths,
    });
  }
  return items;
}

export function getOperationsSectionNavItems(
  roleNameOrContext: string | AccessContext,
): MainNavItem[] {
  const ctx = toAccessContext(roleNameOrContext);
  const items = buildSectionNavItems(ctx, OPERATIONS_SECTION_NAV).filter(
    (item) => item.path !== '/analytics' && item.path !== '/predictive',
  );
  const modules = new Set(resolveModules(ctx));
  const children: { label: string; path: string }[] = [];
  if (modules.has(MODULE_REPORTS_ANALYTICS) || modules.has(MODULE_REPORTS)) {
    children.push({ label: 'Analytics', path: '/analytics' });
  }
  if (canViewReports(ctx)) {
    children.push({ label: 'Predictive Intelligence', path: '/predictive' });
  }
  const financeIndex = items.findIndex((item) => item.path === '/finance');
  if (financeIndex >= 0 && children.length) {
    items[financeIndex] = {
      ...items[financeIndex],
      children,
      activePaths: ['/finance', '/analytics', '/reports', '/predictive'],
    };
    return items;
  }
  if (children.length) {
    items.unshift({
      module: MODULE_DASHBOARD,
      path: children[0].path,
      icon: InsightsRoundedIcon,
      label: 'Analytics & Predictive Intelligence',
      children,
      activePaths: children.map((child) => child.path),
    });
  }
  return items;
}

export function getHrSectionNavItems(
  roleNameOrContext: string | AccessContext,
): MainNavItem[] {
  return buildSectionNavItems(toAccessContext(roleNameOrContext), HR_SECTION_NAV);
}

export function getItSectionNavItems(
  roleNameOrContext: string | AccessContext,
): MainNavItem[] {
  return buildSectionNavItems(toAccessContext(roleNameOrContext), IT_SECTION_NAV);
}

export function canOverrideBillable(roleName: string): boolean {
  return isOperationalManagerRole(roleName);
}

export function canViewAiInsights(roleNameOrContext: string | AccessContext): boolean {
  const ctx = toAccessContext(roleNameOrContext);
  return isOperationalManagerRole(ctx.role_name) || isDesignLeaderRole(ctx.role_name);
}

export { defaultModulesForRole as getDefaultModulesForRole };
export { defaultSpecialPermissionsForRole as getDefaultSpecialPermissionsForRole };
