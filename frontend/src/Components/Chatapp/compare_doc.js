import React, { useState } from "react";
import "./compare_doc.css";

const CompareDocumentComponent = ({ comparisonResult }) => {
  const [expandedSection, setExpandedSection] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState(null);

  const toggleSection = (index) => {
    setExpandedSection((prevIndex) => (prevIndex === index ? null : index));
  };

  const totalExactMatching = comparisonResult?.content?.total_status_counts?.EXACT_MATCHING || 0;
  const totalNewCount = comparisonResult?.content?.total_status_counts?.NEW || 0;
  const totalMissingCount = comparisonResult?.content?.total_status_counts?.MISSING || 0;
  const totalPartialMatching = comparisonResult?.content?.total_status_counts?.PARTIAL_MATCHING || 0;
  const totalUnknownCount = comparisonResult?.content?.total_status_counts?.UNKNOWN || 0;
  const doc1Name = `${comparisonResult?.content?.doc_1_name || "Doc1"}`;
  const doc2Name = `${comparisonResult?.content?.doc_2_name || "Doc2"}`;
  const excelBase64 = comparisonResult?.content?.excel_file || "";


  const handleDownload = () => {
    if (!excelBase64) {
      setDownloadError("No Excel file available for download.");
      return;
    }

    setDownloading(true);
    setDownloadError(null);

    try {
      // Decode base64 string to binary data
      const byteCharacters = atob(excelBase64);
      const byteNumbers = new Array(byteCharacters.length);
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNumbers);
      const blob = new Blob([byteArray], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });

      // Create a link and trigger the download
      const link = document.createElement("a");
      link.href = window.URL.createObjectURL(blob);
      link.download = `${doc1Name}_${doc2Name}.xlsx`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (error) {
      console.error("Download error:", error);
      setDownloadError("Failed to download the Excel file. Please try again.");
    } finally {
      setDownloading(false);
    }
  };

  const highlightIfPresent = (text, highlight) => {
    if (!text || !highlight) return text;
  
    // Extract words inside ** from highlight text
    const regexExtract = /\*\*(.*?)\*\*/g;
    let match;
    const highlightedWords = [];
  
    while ((match = regexExtract.exec(highlight)) !== null) {
      highlightedWords.push(match[1]); // match[1] contains the text inside **
    }
  
    // Wrap matched words in <strong> only if present in text
    const wordRegex = new RegExp(`(${highlightedWords.join("|")})`, "gi"); // Case-insensitive match
    return text.split(wordRegex).map((part, index) =>
      highlightedWords.includes(part) ? <strong key={index} style={{ backgroundColor: "#ffff00" }}>{part}</strong> : part
    );
  };

  return (
    <div className="chat-compare-document">
      {/* Summary Statistics */}
      <div className="summary-statistics">
      <div className="summary-header">
      <h2>Summary Statistics</h2>
      {excelBase64 && (
        <button
        className="export-button"
          onClick={handleDownload}
          disabled={downloading}
          title="Export as Excel"
        >
          <img src="/download_doccomparison.png" alt="download" />
        </button>
      )}
        </div>
      <div className="statistics-container">
        <span className="stat exact-stat">Exact: {totalExactMatching}</span>
        <span className="stat new-stat">New: {totalNewCount}</span>
        <span className="stat partial-stat">Partial: {totalPartialMatching}</span>
        <span className="stat missing-stat">Missing: {totalMissingCount}</span>
      </div>
    </div>

      {/* Comparison Sections */}
      <ul>
        {comparisonResult?.content?.comparison_result_sections?.map((section, index) => (
          <li key={index}>
            <div onClick={() => toggleSection(index)} className="section-item">
              <span className="expand-arrow">
                {expandedSection === index ? "▼" : "▶"}
              </span>
              <div className="section-part">
                <span className="section-title">
                  {`${index + 1}. ${section.section_name}`}
                </span>
                <div className="dashed-line"></div>
              </div>
              <span className="status-summary">
                <span className="exact-match">
                  Exact Matching: {section.EXACT_MATCHING}
                </span>
                <span className="partial-match">
                  Partial Matching: {section.PARTIAL_MATCHING}
                </span>
                <span className="missing">
                  Missing: {section.MISSING}
                </span>
                <span className="new">
                  New: {section.NEW}
                </span>
              </span>
            </div>

            {expandedSection === index && (
              <div>
                <table className="chat-clauses-table">
                  <thead>
                    <tr>
                      <th>Id</th>
                      <th>{doc1Name}</th>
                      <th>{doc2Name}</th>
                      <th>Status</th>
                      <th>Matching Score (%)</th>
                      <th>Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    {section.clauses?.map((clause, clauseIndex) => (
                      <tr key={clauseIndex}>
                        <td>{clause.Id}</td>
                        <td>
                          {clause.doc1_clause}  
                          {/* <a 
                            href={`${clause.doc1_url}`} 
                            target="_blank" 
                            rel="noopener noreferrer">
                            {clause.doc1_page}
                          </a> */}
                        </td>
                        {/* <td>
                            {highlightIfPresent(clause.doc2_clause, highlight)}
                            <a href={`${clause.doc2_url}`} target="_blank" rel="noopener noreferrer">
                              {clause.doc2_page}
                            </a>
                          </td> */}
                         <td>
                          {clause.doc2_clause} 
                          {/* <a  href={`${clause.doc2_url}`}  target="_blank" rel="noopener noreferrer">
                            {clause.doc2_page}
                          </a> */}
                        </td>
                        <td>{clause.status}</td>
                        <td>{clause.score}</td>
                        <td>
                            <ul style={{ paddingLeft: "20px", margin: "0" }}>
                              {clause.bullets
                                .split(/-\s+/) // Split based on bullet format "- "
                                .filter(Boolean) // Remove empty elements
                                .map((point, i) => (
                                  <li
                                    key={i}
                                    style={{
                                      textAlign: "left",
                                      marginBottom: "6px",
                                      lineHeight: "1.4",
                                    }}
                                    dangerouslySetInnerHTML={{
                                      __html: point.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>"), // Bold conversion
                                    }}
                                  />
                                ))}
                            </ul>
                          </td>

                        {/* <td>{clause.bullets}</td> */}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default CompareDocumentComponent;
