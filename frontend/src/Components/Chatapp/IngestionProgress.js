import { useState, useEffect } from "react";
import { CheckCircle, Clock, AlertCircle } from "lucide-react";
import "./IngestionProgress.css"; // ✅ import external CSS
import config from "../../config";

export default function IngestionProgress() {
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchProgress = async () => {
      try {
        setError(null);
        const response = await fetch(config.INGESTION_PROGRESS);

        if (!response.ok) throw new Error("Failed to fetch progress");

        const data = await response.json();

        setProgress({
          progress_percentage: data.overall_progress_percentage || 0,
          current_count: data.total_current_count || 0,
          required_count: data.total_required_count || 0,
          message: data.message || "",
          status: data.status || "not_started",
          regulator: "All Regulators",
          eta_formatted: data.eta_formatted || "Calculating...",
          eta_seconds: data.eta_seconds,
        });

        setLoading(false);
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    };

    fetchProgress();
    const interval = setInterval(fetchProgress, 2000);
    return () => clearInterval(interval);
  }, []);

  if (!loading && (!progress || progress.status === "completed")) return null;

  if (error) {
    return (
      <div className="ingestion-progress-container error">
        <div className="progress-box error-box">
          <div className="flex items-center gap-3">
            <AlertCircle className="text-red-600" size={20} />
            <div>
              <p className="error-text">Error: {error}</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (loading || !progress) {
    return (
      <div className="ingestion-progress-container">
        <div className="progress-box">
          <p className="loading-text">Loading ingestion status...</p>
        </div>
      </div>
    );
  }

  const isCompleted = progress.status === "completed";
  const isInProgress = progress.status === "in_progress";

  const getStatusIcon = () => {
    if (isCompleted)
      return <CheckCircle className="text-green-600" size={20} />;
    if (isInProgress)
      return <Clock className="text-blue-600 animate-spin" size={20} />;
    return <Clock className="text-gray-400" size={20} />;
  };

  const getStatusColor = () => {
    if (isCompleted) return "completed";
    if (isInProgress) return "in_progress";
    return "not_started";
  };

  const getStatusText = () => {
    if (isCompleted) return "Completed";
    if (isInProgress) return "In Progress";
    return "Not Started";
  };

  return (
    <div className={`ingestion-progress-container ${getStatusColor()}`}>
      <div className="progress-box">
        <div className="progress-header">
          <div className="header-left">
            <h3 className="progress-title">Data Ingestion</h3>
            <p className="progress-regulator">{progress.regulator}</p>
          </div>
          <div className="status-badge">
            {getStatusIcon()}
            <span className={`status-text ${getStatusColor()}`}>
              {getStatusText()}
            </span>
          </div>
        </div>

        <div className="progress-content">
          <div className="percentage-row">
            <span className="progress-label">Progress</span>
            <span className="progress-percentage">
              {(progress?.progress_percentage ?? 0).toFixed(1)}%
            </span>
          </div>
          <div className="progress-bar-container">
            <div
              className={`progress-bar-fill ${getStatusColor()}`}
              style={{ width: `${progress?.progress_percentage ?? 0}%` }}
            />
          </div>
        </div>

        <div className="document-count">
          <span className="count-label">Documents Processed</span>
          <span className="count-value">
            {progress.current_count}{" "}
            <span className="count-total">/ {progress.required_count}</span>
          </span>
        </div>

        {isInProgress && progress.eta_formatted && (
          <div className="eta-section">
            <span className="eta-label">Estimated Time Remaining</span>
            <span className="eta-value">{progress.eta_formatted}</span>
          </div>
        )}

        <div className="progress-message">
          <p>{progress.message}</p>
        </div>

        {isCompleted && (
          <div className="completion-message">
            <p>
              ✓ All {progress.required_count} documents have been successfully
              ingested!
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
