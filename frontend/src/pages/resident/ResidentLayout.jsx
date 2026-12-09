import React, { useCallback, useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { LayoutDashboard, PlusCircle, FileText, User, HelpCircle } from 'lucide-react';
import PortalShell from '../../components/layout/PortalShell';
import { fetchComplaints } from '../../api';
import { useI18n } from '../../i18n';

export default function ResidentLayout() {
  const { t } = useI18n();
  const location = useLocation();

  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchComplaints();
      setRecords(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Unable to load complaints.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const navItems = [
    { to: '/resident/dashboard', label: t('nav.residentDashboard'), icon: LayoutDashboard },
    { to: '/resident/report', label: t('nav.reportIssue'), icon: PlusCircle },
    { to: '/resident/complaints', label: t('nav.myComplaints'), icon: FileText },
    { to: '/resident/profile', label: t('nav.profile'), icon: User },
    { to: '/resident/help', label: t('nav.help'), icon: HelpCircle },
  ];

  const pageTitle = location.pathname.includes('/report')
    ? t('resident.formTitle')
    : location.pathname.includes('/complaints/')
      ? t('resident.detailTitle')
      : location.pathname.includes('/complaints')
        ? t('resident.myComplaintsTitle')
        : location.pathname.includes('/profile')
          ? t('resident.profileTitle')
          : location.pathname.includes('/help')
            ? t('resident.helpTitle')
            : t('resident.dashboardTitle');

  return (
    <PortalShell
      navItems={navItems}
      pageTitle={pageTitle}
      portalLabel={t('resident.portalLabel')}
      onRefresh={refresh}
      refreshing={loading}
    >
      <Outlet context={{ records, loading, error, refresh }} />
    </PortalShell>
  );
}
