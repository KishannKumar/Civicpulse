import { useEffect, useState } from 'react';

export function useComplaintActivity(fetchItems, complaintId, revision = 0) {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState({ items: [], loading: true, failed: false });

  useEffect(() => {
    const controller = new AbortController();
    setState({ items: [], loading: true, failed: false });
    fetchItems(complaintId, controller.signal).then(
      (items) => {
        if (!controller.signal.aborted) setState({ items, loading: false, failed: false });
      },
      () => {
        if (!controller.signal.aborted) setState({ items: [], loading: false, failed: true });
      },
    );
    return () => controller.abort();
  }, [fetchItems, complaintId, revision, attempt]);

  return { ...state, reload: () => setAttempt((count) => count + 1) };
}
