import React, {useState, useEffect, useCallback, useRef} from 'react';
import {fetchSavedPriorityQueue, fetchOfficerPhoto} from './api';
import './officer-workspace.css';

export function usePriorityWorkspace(user, records) {
  const [sort, setSort] = useState('newest');
  const [scores, setScores] = useState({});
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [revision, setRevision] = useState(0);
  const refresh = useCallback(() => setRevision(n => n+1), []);
  useEffect(() => {
    if (user?.role !== 'officer') { setScores({}); setSort('newest'); setError(''); setLoading(false); return; }
    const controller = new AbortController();
    setLoading(true); setError('');
    fetchSavedPriorityQueue(controller.signal).then(rows => {
      if (!controller.signal.aborted) setScores(Object.fromEntries((Array.isArray(rows)?rows:[]).map(r => [r.complaint_id,r])));
    }).catch(e => { if (!controller.signal.aborted) { setError(e.message); setScores({}); } })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [user?.role, user?.user_id, records, revision]);
  function saved(record) {
    const s = scores[record.complaint_id];
    return s && ['submitted','under_review','in_progress'].includes(record.status) &&
      s.record_updated_at && record.updated_at && Date.parse(s.record_updated_at)===Date.parse(record.updated_at) &&
      typeof s.priority_score==='number' && Number.isFinite(s.priority_score) ? s : null;
  }
  function order(rows) {
    if (sort!=='priority') return rows;
    return [...rows].sort((a,b) => (saved(b)?.priority_score ?? -1)-(saved(a)?.priority_score ?? -1));
  }
  return {sort,setSort,saved,order,refresh,error,loading};
}
export function PriorityControls({workspace, records}) {
  const count = records.filter(r=>workspace.saved(r)).length;
  return <section className="cp-work-tools">
    <div className="cp-work-row"><div><h3>Complaint priority queue</h3><p>Sort active complaints by their latest saved AI priority. Unanalysed or changed records follow.</p></div>
      <label>Sort by <select value={workspace.sort} onChange={e=>workspace.setSort(e.target.value)}><option value="newest">Newest first</option><option value="priority">Saved priority: highest first</option></select></label>
      <button type="button" className="nav-button" onClick={workspace.refresh} disabled={workspace.loading}>{workspace.loading?'Loading…':'Refresh scores'}</button></div>
    <p>{count} of {records.filter(r=>['submitted','under_review','in_progress'].includes(r.status)).length} active complaints have saved scores. Scores are historical snapshots; analyse again for current waiting time and context.</p>
    {workspace.error && <p role="alert">{workspace.error}</p>}
  </section>;
}
export function SavedPriorityBadge({saved}) {
  if (!saved) return null;
  return <p className="cp-work-saved"><strong>Saved priority: {String(saved.priority_level).toUpperCase()} · {saved.priority_score.toFixed(1)}/100</strong><br/><small>Analysed {new Date(saved.saved_at).toLocaleString()} · not a live score</small></p>;
}
export function OfficerPhoto({record}) {
  const [url,setUrl] = useState(''); const [error,setError]=useState(''); const [loading,setLoading]=useState(false);
  const active=useRef(null); const blobURL=useRef('');
  useEffect(()=>()=>{active.current?.abort(); if(blobURL.current) URL.revokeObjectURL(blobURL.current);},[]);
  async function open() {
    if (url) {URL.revokeObjectURL(blobURL.current);blobURL.current='';setUrl('');return;}
    active.current?.abort(); const controller=new AbortController(); active.current=controller;
    setError('');setLoading(true);
    try {const blob=await fetchOfficerPhoto(record.complaint_id,controller.signal); if(controller.signal.aborted)return;
      blobURL.current=URL.createObjectURL(blob);setUrl(blobURL.current);
    } catch(e) {if(!controller.signal.aborted)setError(e.message||'Photo unavailable.');}
    finally {if(!controller.signal.aborted)setLoading(false);}
  }
  if(!record.image_path) return <p className="cp-work-photo-note">No photograph attached.</p>;
  return <section className="cp-work-photo"><button type="button" className="nav-button" disabled={loading} onClick={open}>{loading?'Loading photograph…':url?'Hide photograph':'View submitted photograph'}</button>
    {url&&<img src={url} alt="Resident-submitted complaint evidence"/>}{error&&<p role="alert">{error}</p>}
  </section>;
}
