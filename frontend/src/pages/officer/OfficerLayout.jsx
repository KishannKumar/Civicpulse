import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  ClipboardList,
  Flame,
  BrainCircuit,
  Radar,
  BarChart3,
  Settings,
} from 'lucide-react';
import PortalShell from '../../components/layout/PortalShell';
import { fetchComplaints, fetchSnapshotSummaries } from '../../api';
import { useI18n } from '../../i18n';
import { isLiveComplaint } from '../../utils/formatters';

export default function OfficerLayout() {
  const { t } = useI18n();
  const location = useLocation();

  const [records, setRecords] = useState([]);
  const [snapshots, setSnapshots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [complaintsRes, snapshotsRes] = await Promise.all([
        fetchComplaints(),
        fetchSnapshotSummaries().catch(() => []),
      ]);
      setRecords(Array.isArray(complaintsRes) ? complaintsRes.filter(isLiveComplaint) : []);
      setSnapshots(Array.isArray(snapshotsRes) ? snapshotsRes : []);
    } catch (err) {
      setError(err.message || 'Unable to load officer workspace data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const snapshotMap = useMemo(() => {
    const map = {};
    snapshots.forEach((s) => {
      map[s.complaint_id] = s;
    });
    return map;
  }, [snapshots]);

  const complaintLookup = useMemo(() => {
    const map = {};
    records.forEach((r) => {
      map[r.complaint_id] = r;
    });
    return map;
  }, [records]);

  const navItems = [
    { to: '/officer/overview', label: t('nav.overview'), icon: LayoutDashboard },
    { to: '/officer/complaints', label: t('nav.complaintManagement'), icon: ClipboardList },
    { to: '/officer/priority-queue', label: t('nav.priorityQueue'), icon: Flame },
    { to: '/officer/intelligence', label: t('nav.aiIntelligence'), icon: BrainCircuit },
    { to: '/officer/radar', label: t('nav.civicRiskRadar'), icon: Radar },
    { to: '/officer/analytics', label: t('nav.analyticsReports'), icon: BarChart3 },
    { to: '/officer/settings', label: t('nav.settings'), icon: Settings },
  ];

  const pageTitle = location.pathname.includes('/complaints/')
    ? t('officer.detailTitle')
    : location.pathname.includes('/complaints')
      ? t('officer.managementTitle')
      : location.pathname.includes('/priority-queue')
        ? t('officer.priorityQueueTitle')
        : location.pathname.includes('/intelligence')
          ? t('officer.aiHubTitle')
          : location.pathname.includes('/radar')
            ? t('officer.radarTitle')
            : location.pathname.includes('/analytics')
              ? t('officer.analyticsTitle')
              : location.pathname.includes('/settings')
                ? t('officer.settingsTitle')
                : t('officer.overviewTitle');

  return (
    <PortalShell
      navItems={navItems}
      pageTitle={pageTitle}
      portalLabel={t('officer.portalLabel')}
      onRefresh={refresh}
      refreshing={loading}
    >
      <Outlet
        context={{
          records,
          snapshots,
          snapshotMap,
          complaintLookup,
          loading,
          error,
          refresh,
        }}
      />
    </PortalShell>
  );
}
