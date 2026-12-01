import {
  Box,
  Divider,
  Drawer,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
} from '@mui/material';
import ArrowBackRoundedIcon from '@mui/icons-material/ArrowBackRounded';
import AdminPanelSettingsRoundedIcon from '@mui/icons-material/AdminPanelSettingsRounded';
import { NavLink, useLocation } from 'react-router-dom';
import { LogoHomeLink } from '../branding/LogoHomeLink';
import { getAdminWorkspaceNav } from '../../config/adminNavigation';
import { useAuth } from '../../context/AuthContext';
import { accessContextFromUser, getSalesNavItems } from '../../utils/permissions';
import { navItemNeedsExactMatch } from '../../utils/navActive';
import { NAV_COMPACT_BREAKPOINT } from '../../hooks/useResponsiveShell';
import { designTokens } from '../../theme/designTokens';

export const ADMIN_DRAWER_WIDTH = 272;

function NavButton({
  path,
  label,
  icon: Icon,
  end = false,
  forceActive = false,
  onNavigate,
}: {
  path: string;
  label: string;
  icon: React.ComponentType<{ fontSize?: 'small' | 'inherit' | 'large' | 'medium' }>;
  end?: boolean;
  forceActive?: boolean;
  onNavigate?: () => void;
}) {
  return (
    <ListItemButton
      component={NavLink}
      to={path}
      end={end || forceActive}
      className={forceActive ? 'active' : undefined}
      onClick={onNavigate}
      sx={{
        mx: 1,
        mb: 0.25,
        borderRadius: `${designTokens.radius.md}px`,
        color: 'rgba(255,255,255,0.68)',
        transition: `all ${designTokens.motion.fast}`,
        '&:hover': {
          bgcolor: designTokens.semantic.sidebarHover,
          color: '#fff',
        },
        '&.active': {
          bgcolor: designTokens.semantic.sidebarActive,
          color: '#fff',
          boxShadow: 'inset 3px 0 0 #60a5fa',
          pl: 'calc(16px - 3px)',
          '& .MuiListItemIcon-root': {
            color: '#93c5fd',
          },
        },
      }}
    >
      <ListItemIcon sx={{ minWidth: 40, color: 'inherit' }}>
        <Icon fontSize="small" />
      </ListItemIcon>
      <ListItemText
        primary={label}
        sx={{
          '& .MuiListItemText-primary': {
            fontWeight: 600,
            fontSize: '0.875rem',
          },
        }}
      />
    </ListItemButton>
  );
}

interface AdminSidebarProps {
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

export function AdminSidebar({ mobileOpen = false, onMobileClose }: AdminSidebarProps) {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const access = accessContextFromUser(user);
  const workspaceNav = getAdminWorkspaceNav(access);
  const salesNav = getSalesNavItems(access);
  const workspacePaths = [...workspaceNav.map((item) => item.path), ...salesNav.map((item) => item.path)];

  const drawerPaperSx = {
    width: ADMIN_DRAWER_WIDTH,
    boxSizing: 'border-box' as const,
    bgcolor: '#0B1220',
    color: 'prosohm.sidebarText',
    backgroundImage: 'linear-gradient(180deg, rgba(15,23,42,1) 0%, rgba(2,6,23,1) 100%)',
    borderRight: '1px solid',
    borderColor: 'rgba(148,163,184,0.12)',
  };

  const nav = (
    <>
      <Toolbar sx={{ px: 2.5, minHeight: '72px !important' }}>
        <LogoHomeLink light size="md" to="/admin/dashboard" />
      </Toolbar>

      <Box sx={{ px: 1, pb: 2, overflow: 'auto', maxHeight: 'calc(100dvh - 72px)' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, py: 1 }}>
          <AdminPanelSettingsRoundedIcon sx={{ fontSize: 16, color: '#93c5fd' }} />
          <Typography variant="overline" sx={{ color: 'prosohm.sidebarTextMuted' }}>
            System Administration
          </Typography>
        </Box>

        <List disablePadding>
          {workspaceNav.map((item) => (
            <NavButton
              key={item.path}
              path={item.path}
              label={item.label}
              icon={item.icon}
              end={navItemNeedsExactMatch(item.path, workspacePaths)}
              onNavigate={onMobileClose}
            />
          ))}
        </List>

        {salesNav.length > 0 ? (
          <>
            <Divider sx={{ my: 2, borderColor: 'rgba(148,163,184,0.16)' }} />
            <Box sx={{ px: 2, py: 0.5 }}>
              <Typography variant="overline" sx={{ color: 'prosohm.sidebarTextMuted' }}>
                Sales
              </Typography>
            </Box>
            <List disablePadding>
              {salesNav.map((item) => (
                <NavButton
                  key={item.path}
                  path={item.path}
                  label={item.label}
                  icon={item.icon}
                  end={navItemNeedsExactMatch(item.path, workspacePaths)}
                  forceActive={Boolean(item.activePaths?.includes(pathname))}
                  onNavigate={onMobileClose}
                />
              ))}
            </List>
          </>
        ) : null}

        <Divider sx={{ my: 2, borderColor: 'rgba(148,163,184,0.16)' }} />

        <List disablePadding>
          <NavButton
            path="/dashboard"
            label="Engineering Operations"
            icon={ArrowBackRoundedIcon}
            end
            onNavigate={onMobileClose}
          />
        </List>
      </Box>
    </>
  );

  return (
    <>
      <Drawer
        variant="temporary"
        open={mobileOpen}
        onClose={onMobileClose}
        ModalProps={{ keepMounted: true }}
        sx={{
          display: { xs: 'block', [NAV_COMPACT_BREAKPOINT]: 'none' },
          [`& .MuiDrawer-paper`]: drawerPaperSx,
        }}
      >
        {nav}
      </Drawer>
      <Drawer
        variant="permanent"
        open
        sx={{
          display: { xs: 'none', [NAV_COMPACT_BREAKPOINT]: 'block' },
          width: ADMIN_DRAWER_WIDTH,
          flexShrink: 0,
          [`& .MuiDrawer-paper`]: drawerPaperSx,
        }}
      >
        {nav}
      </Drawer>
    </>
  );
}
