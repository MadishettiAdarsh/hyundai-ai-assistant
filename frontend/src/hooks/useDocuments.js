import { useCallback, useEffect, useState } from 'react';
import { documentsApi, extractErrorMessage } from '../services/api';

export function useDocuments(initialFilters = {}) {
  const [documents, setDocuments] = useState([]);
  const [availableModels, setAvailableModels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDocuments = useCallback(async (filters = initialFilters) => {
    setLoading(true);
    setError('');
    try {
      const data = await documentsApi.list(filters);
      setDocuments(data.documents || []);
      setAvailableModels(data.available_models || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to fetch uploaded brochures.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments(initialFilters);
  }, [fetchDocuments]);

  return {
    documents,
    availableModels,
    loading,
    error,
    refresh: fetchDocuments,
  };
}
