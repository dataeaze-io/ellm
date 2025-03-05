// import React, { useState, useRef, useEffect } from "react";
// import "./compare_doc.css";

// const CompareDocumentComponent = ({ comparisonResult }) => {
//   const [expandedSection, setExpandedSection] = useState(null);
//   const [downloading, setDownloading] = useState(false);
//   const [downloadError, setDownloadError] = useState(null);
//   const [selectedFilter, setSelectedFilter] = useState(null); 
//   const tableContainerRef = useRef(null);
//   const [isHeaderSticky, setIsHeaderSticky] = useState(false);

//   const toggleSection = (index) => {
//     setExpandedSection((prevIndex) => (prevIndex === index ? null : index));
//   };

//   const totalExactMatching = comparisonResult?.content?.total_status_counts?.EXACT_MATCHING || 0;
//   const totalNewCount = comparisonResult?.content?.total_status_counts?.NEW || 0;
//   const totalMissingCount = comparisonResult?.content?.total_status_counts?.MISSING || 0;
//   const totalPartialMatching = comparisonResult?.content?.total_status_counts?.PARTIAL_MATCHING || 0;

//   const doc1Name = `${comparisonResult?.content?.doc_1_name || "Doc1"}`;
//   const doc2Name = `${comparisonResult?.content?.doc_2_name || "Doc2"}`;
//   const excelBase64 = comparisonResult?.content?.excel_file || "";

//   const handleFilterClick = (status) => {
//     setSelectedFilter(status === selectedFilter ? null : status); 
//   };
//   const handleDownload = () => {
//     if (!excelBase64) {
//       setDownloadError("No Excel file available for download.");
//       return;
//     }

//     setDownloading(true);
//     setDownloadError(null);

//     try {
//       // Decode base64 string to binary data
//       const byteCharacters = atob(excelBase64);
//       const byteNumbers = new Array(byteCharacters.length);
//       for (let i = 0; i < byteCharacters.length; i++) {
//         byteNumbers[i] = byteCharacters.charCodeAt(i);
//       }
//       const byteArray = new Uint8Array(byteNumbers);
//       const blob = new Blob([byteArray], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });

//       // Create a link and trigger the download
//       const link = document.createElement("a");
//       link.href = window.URL.createObjectURL(blob);
//       link.download = `${doc1Name}_${doc2Name}.xlsx`;
//       document.body.appendChild(link);
//       link.click();
//       document.body.removeChild(link);
//     } catch (error) {
//       console.error("Download error:", error);
//       setDownloadError("Failed to download the Excel file. Please try again.");
//     } finally {
//       setDownloading(false);
//     }
//   };
//   useEffect(() => {
//     const handleScroll = () => {
//       if (tableContainerRef.current) {
//         const { scrollTop } = tableContainerRef.current;
//         setIsHeaderSticky(scrollTop > 0);
//       }
//     };

//     if (tableContainerRef.current) {
//       tableContainerRef.current.addEventListener("scroll", handleScroll);
//     }

//     return () => {
//       if (tableContainerRef.current) {
//         tableContainerRef.current.removeEventListener("scroll", handleScroll);
//       }
//     };
//   }, []);

//   return (
//     <div className="chat-compare-document">
//       <div className="docName">
//         <span>Document 1 : {doc1Name} Document 2 : {doc2Name}</span>
//       </div>
//       <div className="summary-statistics">
//       <div className="summary-header">
//       <h2>Summary Statistics</h2>
//       {excelBase64 && (
//         <button
//         className="export-button"
//           onClick={handleDownload}
//           disabled={downloading}
//           title="Export as Excel"
//         >
//           <img src="/download_doccomparison.png" alt="download" />
//         </button>
//       )}
//         </div>
//         <div className="statistics-container">
//           <button 
//             className={`stat exact-stat ${selectedFilter === "EXACT_MATCHING" ? "active-filter" : ""}`} 
//             onClick={() => handleFilterClick("EXACT_MATCHING")}
//           >
//             Exact: {totalExactMatching}
//           </button>
//           <button 
//             className={`stat new-stat ${selectedFilter === "NEW" ? "active-filter" : ""}`} 
//             onClick={() => handleFilterClick("NEW")}
//           >
//             New: {totalNewCount}
//           </button>
//           <button 
//             className={`stat partial-stat ${selectedFilter === "PARTIAL_MATCHING" ? "active-filter" : ""}`} 
//             onClick={() => handleFilterClick("PARTIAL_MATCHING")}
//           >
//             Partial: {totalPartialMatching}
//           </button>
//           <button 
//             className={`stat missing-stat ${selectedFilter === "MISSING" ? "active-filter" : ""}`} 
//             onClick={() => handleFilterClick("MISSING")}
//           >
//             Missing: {totalMissingCount}
//           </button>
//         </div>
//       </div>

//       <ul>
//         {comparisonResult?.content?.comparison_result_sections?.map((section, index) => (
//           <li key={index}>
//              <div onClick={() => toggleSection(index)} className="section-item">
//               <span className="expand-arrow">
//                 {expandedSection === index ? "▼" : "▶"}
//               </span>
//               <div className="section-part">
//                 <span className="section-title">
//                   {`${index + 1}. ${section.section_name}`}
//                 </span>
//                 <div className="dashed-line"></div>
//               </div>
//               <span className="status-summary">
//                 <span className="exact-match">
//                   Exact Matching: {section.EXACT_MATCHING}
//                 </span>
//                 <span className="partial-match">
//                   Partial Matching: {section.PARTIAL_MATCHING}
//                 </span>
//                 <span className="missing">
//                   Missing: {section.MISSING}
//                 </span>
//                 <span className="new">
//                   New: {section.NEW}
//                 </span>
//               </span>
//             </div>

//             {expandedSection === index && (
//               <div ref={tableContainerRef}>
//                 <table className={`chat-clauses-table ${isHeaderSticky ? "sticky-header" : ""}`}>
//                   <thead>
//                     <tr>
//                       <th>Id</th>
//                       <th>{doc1Name}</th>
//                       <th>{doc2Name}</th>
//                       <th>Status</th>
//                       <th>Matching Score (%)</th>
//                       <th>Description</th>
//                     </tr>
//                   </thead>
//                   <tbody>
//                     {section.clauses
//                       ?.filter((clause) => !selectedFilter || clause.status === selectedFilter)
//                       .map((clause, clauseIndex) => (
//                         <tr key={clauseIndex}>
//                           <td>{clause.Id}</td>
//                           <td>{clause.doc1_clause}</td>
//                           <td>{clause.doc2_clause}</td>
//                           <td>{clause.status}</td>
//                           <td>{clause.score}</td>
//                           <td>{clause.bullets}</td>
//                         </tr>
//                       ))}
//                   </tbody>
//                 </table>
//               </div>
//             )}
//           </li>
//         ))}
//       </ul>
//     </div>
//   );
// };

// export default CompareDocumentComponent;

import React, { useState, useRef, useEffect } from "react";
import "./compare_doc.css";

const CompareDocumentComponent = ({ comparisonResult }) => {
  const [expandedSection, setExpandedSection] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const [selectedFilter, setSelectedFilter] = useState(null);
  const [sectionFilters, setSectionFilters] = useState({});
  const tableContainerRef = useRef(null);
  const [isHeaderSticky, setIsHeaderSticky] = useState(false);
  const [downloadError, setDownloadError] = useState(null);

  const totalExactMatching = comparisonResult?.content?.total_status_counts?.EXACT_MATCHING || 0;
  const totalNewCount = comparisonResult?.content?.total_status_counts?.NEW || 0;
  const totalMissingCount = comparisonResult?.content?.total_status_counts?.MISSING || 0;
  const totalPartialMatching = comparisonResult?.content?.total_status_counts?.PARTIAL_MATCHING || 0;

  const doc1Name = `${comparisonResult?.content?.doc_1_name || "Doc1"}`;
  const doc2Name = `${comparisonResult?.content?.doc_2_name || "Doc2"}`;
  const excelBase64 = comparisonResult?.content?.excel_file || "";


  const toggleSection = (index) => {
    setExpandedSection((prevIndex) => (prevIndex === index ? null : index));
  };

  const handleFilterClick = (status) => {
    setSelectedFilter(status === selectedFilter ? null : status);
  };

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

  const handleSectionFilterClick = (index, status) => {
    setSectionFilters((prevFilters) => ({
      ...prevFilters,
      [index]: prevFilters[index] === status ? null : status,
    }));
  };

  useEffect(() => {
    const handleScroll = () => {
      if (tableContainerRef.current) {
        const { scrollTop } = tableContainerRef.current;
        setIsHeaderSticky(scrollTop > 0);
      }
    };

    if (tableContainerRef.current) {
      tableContainerRef.current.addEventListener("scroll", handleScroll);
    }

    return () => {
      if (tableContainerRef.current) {
        tableContainerRef.current.removeEventListener("scroll", handleScroll);
      }
    };
  }, []);

  return (
    <div className="chat-compare-document">
      <div className="docName">
        <span>Document 1: {comparisonResult?.content?.doc_1_name || "Doc1"} Document 2: {comparisonResult?.content?.doc_2_name || "Doc2"}</span>
      </div>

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
          <button className={`stat exact-stat ${selectedFilter === "EXACT_MATCHING" ? "active-filter" : ""}`} onClick={() => handleFilterClick("EXACT_MATCHING")}>
            Exact: {comparisonResult?.content?.total_status_counts?.EXACT_MATCHING || 0}
          </button>
          <button className={`stat new-stat ${selectedFilter === "NEW" ? "active-filter" : ""}`} onClick={() => handleFilterClick("NEW")}>
            New: {comparisonResult?.content?.total_status_counts?.NEW || 0}
          </button>
          <button className={`stat partial-stat ${selectedFilter === "PARTIAL_MATCHING" ? "active-filter" : ""}`} onClick={() => handleFilterClick("PARTIAL_MATCHING")}>
            Partial: {comparisonResult?.content?.total_status_counts?.PARTIAL_MATCHING || 0}
          </button>
          <button className={`stat missing-stat ${selectedFilter === "MISSING" ? "active-filter" : ""}`} onClick={() => handleFilterClick("MISSING")}>
            Missing: {comparisonResult?.content?.total_status_counts?.MISSING || 0}
          </button>
        </div>
      </div>

      <ul>
        {comparisonResult?.content?.comparison_result_sections?.map((section, index) => (
          <li key={index}>
            <div onClick={() => toggleSection(index)} className="section-item">
              <span className="expand-arrow">{expandedSection === index ? "▼" : "▶"}</span>
              <div className="section-part">
                <span className="section-title">{`${index + 1}. ${section.section_name}`}</span>
                <div className="dashed-line"></div>
              </div>
              <span className="status-summary">
                <button className={`stat exact-match ${sectionFilters[index] === "EXACT_MATCHING" ? "active-filter" : ""}`} onClick={(e) => { e.stopPropagation(); handleSectionFilterClick(index, "EXACT_MATCHING"); }}>
                  Exact: {section.EXACT_MATCHING}
                </button>
                <button className={`stat partial-match ${sectionFilters[index] === "PARTIAL_MATCHING" ? "active-filter" : ""}`} onClick={(e) => { e.stopPropagation(); handleSectionFilterClick(index, "PARTIAL_MATCHING"); }}>
                  Partial: {section.PARTIAL_MATCHING}
                </button>
                <button className={`stat missing ${sectionFilters[index] === "MISSING" ? "active-filter" : ""}`} onClick={(e) => { e.stopPropagation(); handleSectionFilterClick(index, "MISSING"); }}>
                  Missing: {section.MISSING}
                </button>
                <button className={`stat new ${sectionFilters[index] === "NEW" ? "active-filter" : ""}`} onClick={(e) => { e.stopPropagation(); handleSectionFilterClick(index, "NEW"); }}>
                  New: {section.NEW}
                </button>
              </span>
            </div>

            {expandedSection === index && (
              <div ref={tableContainerRef}>
                <table className={`chat-clauses-table ${isHeaderSticky ? "sticky-header" : ""}`}>
                  <thead>
                    <tr>
                      <th>Id</th>
                      <th>{comparisonResult?.content?.doc_1_name || "Doc1"}</th>
                      <th>{comparisonResult?.content?.doc_2_name || "Doc2"}</th>
                      <th>Status</th>
                      <th>Description</th>
                      <th>Matching Score (%)</th>                   
                    </tr>
                  </thead>
                  <tbody>
                    {section.clauses
                      ?.filter((clause) => 
                        (!selectedFilter || clause.status === selectedFilter) && 
                        (!sectionFilters[index] || clause.status === sectionFilters[index])
                      )
                      .map((clause, clauseIndex) => (
                        <tr key={clauseIndex}>
                          <td>{clause.Id}</td>
                          <td>{clause.doc1_clause}</td>
                          <td>{clause.doc2_clause}</td>
                          <td>{clause.status}</td>
                          <td>{clause.bullets}</td>
                          <td>{clause.score}</td>
                          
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
