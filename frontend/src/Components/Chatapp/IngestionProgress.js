import { useState, useEffect } from "react";
import { CheckCircle, Clock, AlertCircle, ChevronDown } from "lucide-react";
import "./IngestionProgress.css"; // ✅ import external CSS
import config from "../../config";

export default function IngestionProgress({ modalMode = false, cachedGraphProgressData = null }) {
  const [databaseProgress, setDatabaseProgress] = useState(null);
  const [azureProgress, setAzureProgress] = useState(null);
  const [graphProgress, setGraphProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedCards, setExpandedCards] = useState({
    database: false,
    azure: false,
    graph: false,
  });

  useEffect(() => {
    // In modal mode with cached data, use it immediately
    if (modalMode && cachedGraphProgressData) {
      setGraphProgress({
        progress_percentage: cachedGraphProgressData.overall_progress_percentage || 0,
        current_count: cachedGraphProgressData.current_nodes || 0,
        required_count: cachedGraphProgressData.total_nodes_expected || 0,
        current_relationships: cachedGraphProgressData.current_relationships || 0,
        required_relationships: cachedGraphProgressData.total_relationships_expected || 0,
        node_progress_percentage: cachedGraphProgressData.node_progress_percentage || 0,
        relationship_progress_percentage: cachedGraphProgressData.relationship_progress_percentage || 0,
        message: cachedGraphProgressData.message || "",
        status: cachedGraphProgressData.status || "not_started",
        regulator: "Nodes and Relationship Database",
        eta_formatted: cachedGraphProgressData.eta_formatted || "Calculating...",
        eta_seconds: cachedGraphProgressData.eta_seconds,
      });
      setLoading(false);
      return; // Don't fetch or poll in modal mode
    }

    const fetchProgress = async () => {
      try {
        setError(null);

        // Fetch both APIs in parallel for faster response
        const [ingestionResponse, graphResponse] = await Promise.all([
          fetch(config.INGESTION_PROGRESS),
          fetch(config.GRAPH_INGESTION_PROGRESS)
        ]);

        // Process ingestion_progress API (database + azure)
        if (ingestionResponse.ok) {
          const data = await ingestionResponse.json();

          // Extract database_ingestion progress
          if (data.database_ingestion) {
            setDatabaseProgress({
              progress_percentage: data.database_ingestion.overall_progress_percentage || 0,
              current_count: data.database_ingestion.total_current_count || 0,
              required_count: data.database_ingestion.total_required_count || 0,
              message: data.database_ingestion.message || "",
              status: data.database_ingestion.status || "not_started",
              regulator: "All Regulators",
              eta_formatted: data.database_ingestion.eta_formatted || "Calculating...",
              eta_seconds: data.database_ingestion.eta_seconds,
            });
          }

          // Extract azure_search_migration progress
          if (data.azure_search_migration) {
            setAzureProgress({
              progress_percentage: data.azure_search_migration.overall_progress_percentage || 0,
              current_count: data.azure_search_migration.total_current_count || 0,
              required_count: data.azure_search_migration.total_expected_count || 0,
              message: data.azure_search_migration.message || "",
              status: data.azure_search_migration.status || "not_started",
              regulator: "All Regulators Index",
              eta_formatted: data.azure_search_migration.eta_formatted || "Calculating...",
              eta_seconds: data.azure_search_migration.eta_seconds,
            });
          }
        }

        // Process graph_ingestion_progress API
        if (graphResponse.ok) {
          const graphData = await graphResponse.json();

          setGraphProgress({
            progress_percentage: graphData.overall_progress_percentage || 0,
            current_count: graphData.current_nodes || 0,
            required_count: graphData.total_nodes_expected || 0,
            current_relationships: graphData.current_relationships || 0,
            required_relationships: graphData.total_relationships_expected || 0,
            node_progress_percentage: graphData.node_progress_percentage || 0,
            relationship_progress_percentage: graphData.relationship_progress_percentage || 0,
            message: graphData.message || "",
            status: graphData.status || "not_started",
            regulator: "Nodes and Relationship Database",
            eta_formatted: graphData.eta_formatted || "Calculating...",
            eta_seconds: graphData.eta_seconds,
          });
        }

        setLoading(false);
      } catch (err) {
        console.error("Error fetching progress:", err);
        setError(err.message);
        setLoading(false);
      }
    };

    fetchProgress();
    const interval = setInterval(fetchProgress, 60000);
    return () => clearInterval(interval);
  }, [modalMode, cachedGraphProgressData]);

  // Toggle expand/collapse
  const toggleCard = (cardId) => {
    setExpandedCards(prev => ({
      ...prev,
      [cardId]: !prev[cardId]
    }));
  };

  // Helper functions for status
  const getStatusIcon = (status) => {
    if (status === "completed")
      return <CheckCircle className="text-green-600" size={20} />;
    if (status === "in_progress")
      return <Clock className="text-blue-600 animate-spin" size={20} />;
    return <Clock className="text-gray-400" size={20} />;
  };

  const getStatusColor = (status) => {
    if (status === "completed") return "completed";
    if (status === "in_progress") return "in_progress";
    return "not_started";
  };

  const getStatusText = (status) => {
    if (status === "completed") return "Completed";
    if (status === "in_progress") return "In Progress";
    return "Not Started";
  };

  // Render progress box component
  const renderProgressBox = (progress, title, cardId) => {
    if (!progress || progress.status === "completed") return null;

    const isCompleted = progress.status === "completed";
    const isInProgress = progress.status === "in_progress";
    const isExpanded = expandedCards[cardId];

    return (
      <div className={`ingestion-progress-container ${getStatusColor(progress.status)}`}>
        <div
          className={`progress-box ${isExpanded ? 'expanded' : 'collapsed'}`}
          onClick={() => toggleCard(cardId)}
        >
          {/* Compact Header - Always Visible */}
          <div className="compact-header">
            <div className="compact-title-section">
              <div className="progress-header" style={{ marginBottom: 0 }}>
                <div className="header-left">
                  <h3 className="progress-title">{title}</h3>
                  <p className="progress-regulator">{progress.regulator}</p>
                </div>
                <div className="status-badge">
                  {getStatusIcon(progress.status)}
                  <span className={`status-text ${getStatusColor(progress.status)}`}>
                    {getStatusText(progress.status)}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Compact Progress Bar - Always Visible (hidden for graph card) */}
          {cardId !== "graph" && (
            <div className="compact-progress-section">
              <div className="compact-progress-bar">
                <div
                  className={`compact-progress-fill ${getStatusColor(progress.status)}`}
                  style={{ width: `${progress?.progress_percentage ?? 0}%` }}
                />
              </div>
              <span className="compact-percentage">
                {(progress?.progress_percentage ?? 0).toFixed(2)}%
              </span>
            </div>
          )}

          {/* Expandable Content - Hidden when collapsed */}
          <div className="expandable-content">
            {/* For graph progress, show nodes and relationships separately */}
            {cardId === "graph" ? (
              <>
                {/* Nodes Progress */}
                <div className="sub-progress-section">
                  <div className="document-count" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className="count-label">Nodes Ingested</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="count-value">
                        {progress.current_count}{" "}
                        <span className="count-total">/ {progress.required_count}</span>
                      </span>
                      {progress.node_progress_percentage >= 100 ? (
                        <span style={{
                          fontSize: '12px',
                          color: '#16a34a',
                          fontWeight: '600',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px'
                        }}>
                          <CheckCircle size={14} /> Completed
                        </span>
                      ) : progress.node_progress_percentage > 0 ? (
                        <span style={{ fontSize: '12px', color: '#2563eb', fontWeight: '600' }}>In Progress</span>
                      ) : (
                        <span style={{ fontSize: '12px', color: '#6b7280', fontWeight: '600' }}>Not Started</span>
                      )}
                    </div>
                  </div>
                  <div className="compact-progress-section" style={{ marginTop: '8px' }}>
                    <div className="compact-progress-bar">
                      <div
                        className={`compact-progress-fill ${progress.node_progress_percentage >= 100 ? 'completed' : progress.node_progress_percentage > 0 ? 'in_progress' : 'not_started'}`}
                        style={{ width: `${Math.min(progress?.node_progress_percentage ?? 0, 100)}%` }}
                      />
                    </div>
                    <span className="compact-percentage">
                      {Math.min(progress?.node_progress_percentage ?? 0, 100).toFixed(2)}%
                    </span>
                  </div>
                </div>

                {/* Relationships Progress */}
                <div className="sub-progress-section" style={{ marginTop: '16px' }}>
                  <div className="document-count" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className="count-label">Relationships Ingested</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="count-value">
                        {progress.current_relationships}{" "}
                        <span className="count-total">/ {progress.required_relationships}</span>
                      </span>
                      {progress.relationship_progress_percentage >= 100 ? (
                        <span style={{
                          fontSize: '12px',
                          color: '#16a34a',
                          fontWeight: '600',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px'
                        }}>
                          <CheckCircle size={14} /> Completed
                        </span>
                      ) : progress.relationship_progress_percentage > 0 ? (
                        <span style={{ fontSize: '12px', color: '#2563eb', fontWeight: '600' }}>In Progress</span>
                      ) : (
                        <span style={{ fontSize: '12px', color: '#6b7280', fontWeight: '600' }}>Not Started</span>
                      )}
                    </div>
                  </div>
                  <div className="compact-progress-section" style={{ marginTop: '8px' }}>
                    <div className="compact-progress-bar">
                      <div
                        className={`compact-progress-fill ${progress.relationship_progress_percentage >= 100 ? 'completed' : progress.relationship_progress_percentage > 0 ? 'in_progress' : 'not_started'}`}
                        style={{ width: `${progress?.relationship_progress_percentage ?? 0}%` }}
                      />
                    </div>
                    <span className="compact-percentage">
                      {(progress?.relationship_progress_percentage ?? 0).toFixed(2)}%
                    </span>
                  </div>
                </div>
              </>
            ) : (
              <div className="document-count">
                <span className="count-label">Documents Processed</span>
                <span className="count-value">
                  {progress.current_count}{" "}
                  <span className="count-total">/ {progress.required_count}</span>
                </span>
              </div>
            )}

            {cardId === "graph" && (isInProgress || progress.status === "not_started") ? (
              <div className="eta-section">
                <span className="eta-label">
                  {progress.status === "not_started"
                    ? "Estimated Time"
                    : progress.node_progress_percentage >= 100 && progress.relationship_progress_percentage === 0
                    ? "Estimated Time for Relationships"
                    : "Estimated Time Remaining"}
                </span>
                <span className="eta-value">
                  {progress.relationship_progress_percentage === 0 && progress.node_progress_percentage >= 100
                    ? "Relationships ingestion not started yet"
                    : progress.eta_formatted}
                </span>
              </div>
            ) : (isInProgress || progress.status === "not_started") && progress.eta_formatted ? (
              <div className="eta-section">
                <span className="eta-label">Estimated Time{progress.status === "not_started" ? "" : " Remaining"}</span>
                <span className="eta-value">{progress.eta_formatted}</span>
              </div>
            ) : null}

            {cardId === "graph" ? (
              <div className="progress-message">
                <p>
                  {progress.node_progress_percentage >= 100 && progress.relationship_progress_percentage === 0
                    ? "Nodes ingestion completed. Relationships ingestion will begin shortly."
                    : progress.node_progress_percentage >= 100 && progress.relationship_progress_percentage > 0 && progress.relationship_progress_percentage < 100
                    ? `Nodes ingestion completed. Relationships ingestion in progress: ${progress.relationship_progress_percentage.toFixed(2)}% completed.`
                    : progress.message}
                </p>
              </div>
            ) : (
              <div className="progress-message">
                <p>{progress.message}</p>
              </div>
            )}

            {isCompleted && (
              <div className="completion-message">
                <p>
                  ✓ {cardId === "graph"
                    ? `All ${progress.required_count} nodes and ${progress.required_relationships} relationships have been successfully ingested!`
                    : `All ${progress.required_count} documents have been successfully processed!`
                  }
                </p>
              </div>
            )}
          </div>

          {/* Collapse/Expand Indicator */}
          <div className="collapse-indicator">
            <span>{isExpanded ? 'Click to collapse' : 'Click for details'}</span>
            <ChevronDown size={14} />
          </div>
        </div>
      </div>
    );
  };

  // Show error if fetch failed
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

  // Show loading only during initial fetch
  if (loading) {
    return (
      <div className="ingestion-progress-container">
        <div className="progress-box">
          <p className="loading-text">Loading ingestion status...</p>
        </div>
      </div>
    );
  }

  // In modal mode, only show graph progress
  if (modalMode) {
    return (
      <div>
        {renderProgressBox(graphProgress, "Graph Database Ingestion", "graph")}
      </div>
    );
  }

  // Check if text and vector are complete
  const databaseCompleted = databaseProgress && databaseProgress.status === "completed";
  const azureCompleted = azureProgress && azureProgress.status === "completed";

  // If text+vector are complete, don't show graph progress in main chat (only in modal)
  const showGraphInMain = !(databaseCompleted && azureCompleted);

  // Check if any processes are active (in_progress or not_started) - hide only if all completed
  const hasActiveProgress =
    (databaseProgress && (databaseProgress.status === "in_progress" || databaseProgress.status === "not_started")) ||
    (azureProgress && (azureProgress.status === "in_progress" || azureProgress.status === "not_started")) ||
    (graphProgress && (graphProgress.status === "in_progress" || graphProgress.status === "not_started"));

  if (!hasActiveProgress) {
    return null;
  }

  // Render progress bars for active processes
  return (
    <div>
      {renderProgressBox(databaseProgress, "Text Database Ingestion", "database")}
      {renderProgressBox(azureProgress, "Vector Database Ingestion", "azure")}
      {showGraphInMain && renderProgressBox(graphProgress, "Graph Database Ingestion", "graph")}
    </div>
  );
}

