
import React, { useState, useEffect } from 'react';

import {
  analyseExistingComplaint,
  fetchComplaintImage,
} from './api';

export default function OfficerAiPanel({
  record,
  formatCategory,
}) {
  const [imageUrl, setImageUrl] = useState('');
  const [imageError, setImageError] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    let objectUrl = '';

    setImageUrl('');
    setImageError('');
    setAnalysis(null);

    if (!record.image_path) {
      setImageError('No photograph submitted.');
      return;
    }

    async function loadImage() {
      try {
        const blob = await fetchComplaintImage(
          record.complaint_id
        );

        if (!cancelled) {
          objectUrl = URL.createObjectURL(blob);
          setImageUrl(objectUrl);
        }
      } catch (err) {
        if (!cancelled) {
          setImageError(err.message);
        }
      }
    }

    loadImage();

    return () => {
      cancelled = true;

      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [record.complaint_id, record.image_path]);

  async function handleAnalyse() {
    setLoading(true);
    setError('');
    setAnalysis(null);

    try {
      const response = await analyseExistingComplaint(
        record.complaint_id
      );

      setAnalysis(response.analysis);
    } catch (err) {
      setError(err.message || 'AI analysis failed.');
    } finally {
      setLoading(false);
    }
  }

  function formatScore(score) {
    return Number.isFinite(score)
      ? score.toFixed(3)
      : 'Unavailable';
  }

  return (
    <div className="ai-panel">

      <h3>AI Photo Identifier</h3>

      <h4>Submitted Photograph</h4>

      {imageUrl && (
        <img
          src={imageUrl}
          alt="Resident complaint photograph"
          style={{
            width: '100%',
            maxHeight: '360px',
            objectFit: 'contain',
            borderRadius: '12px',
            background: '#e2e8f0',
            marginBottom: '15px',
          }}
        />
      )}

      {imageError && (
        <p className="ai-warning">
          {imageError}
        </p>
      )}

      {!imageUrl && !imageError && (
        <p>Loading photograph...</p>
      )}

      <button
        type="button"
        className="submit-button"
        onClick={handleAnalyse}
        disabled={loading || !imageUrl}
      >
        {loading
          ? 'Analysing complaint...'
          : analysis
            ? 'Reanalyse Complaint'
            : 'Analyse Complaint with AI'}
      </button>

      {loading && (
        <p role="status">
          Processing the submitted photograph
          and description using CLIP and MiniLM...
        </p>
      )}

      {error && (
        <div className="ai-warning" role="alert">
          {error}
        </div>
      )}

      {analysis && (
        <div className="ai-results">

          <h3>AI Analysis Results</h3>

          <div className="ai-result-grid">

            <div className="ai-result-item">
              <small>Reported Category</small>
              <strong>
                {formatCategory(record.category)}
              </strong>
            </div>

            <div className="ai-result-item">
              <small>AI Predicted Category</small>
              <strong>
                {analysis.category
                  ? formatCategory(analysis.category)
                  : 'Not identified'}
              </strong>
            </div>

            <div className="ai-result-item">
              <small>Image Matching Score</small>
              <strong>
                {formatScore(
                  analysis.image_prediction?.matching_score
                )}
              </strong>
            </div>

            <div className="ai-result-item">
              <small>Text Similarity Score</small>
              <strong>
                {formatScore(
                  analysis.text_prediction?.matching_score
                )}
              </strong>
            </div>

            <div className="ai-result-item">
              <small>AI Decision</small>
              <strong>
                {!analysis.accepted
                  ? 'Not Accepted by AI'
                  : analysis.review_required
                    ? 'Review Required'
                    : 'Accepted by AI'}
              </strong>
            </div>

            <div className="ai-result-item">
              <small>Category Agreement</small>
              <strong>
                {!analysis.category
                  ? 'Undetermined'
                  : analysis.category === record.category
                    ? 'Matched'
                    : 'Mismatch'}
              </strong>
            </div>

          </div>

          <h4>Prediction Breakdown</h4>

          <p>
            Image prediction:{' '}
            {analysis.image_prediction
              ? formatCategory(
                  analysis.image_prediction.category
                )
              : 'Unavailable'}
          </p>

          <p>
            Text prediction:{' '}
            {analysis.text_prediction
              ? formatCategory(
                  analysis.text_prediction.category
                )
              : 'Unavailable'}
          </p>

          <p>
            Decision method:{' '}
            {analysis.decision_method?.replaceAll('_', ' ')}
          </p>

          <h4>Visual Evidence</h4>

          {analysis.visual_evidence?.length > 0 ? (
            <div className="ai-evidence-list">

              {analysis.visual_evidence.map((item) => (
                <div
                  className="ai-evidence-item"
                  key={item.label}
                >
                  <div className="ai-evidence-heading">
                    <strong>
                      {item.label.replaceAll('_', ' ')}
                    </strong>

                    <span>
                      {formatScore(item.score)}
                    </span>
                  </div>

                  <div className="ai-score-track">
                    <div
                      className="ai-score-fill"
                      style={{
                        width: `${item.score * 100}%`,
                      }}
                    />
                  </div>

                  <small>
                    {item.state === 'present'
                      ? 'Possible evidence detected'
                      : 'Uncertain evidence'}
                  </small>
                </div>
              ))}

            </div>
          ) : (
            <p>No visual evidence available.</p>
          )}

          {analysis.review_reasons?.length > 0 && (
            <div className="ai-warning">
              <strong>Officer Review Notes</strong>

              <ul>
                {analysis.review_reasons.map((reason, index) => (
                  <li key={index}>{reason}</li>
                ))}
              </ul>
            </div>
          )}

          <small>
            AI findings are advisory. Matching scores
            are not calibrated probabilities.
            Final decisions remain with the officer.
          </small>

        </div>
      )}

    </div>
  );
}
