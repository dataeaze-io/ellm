import React, { useState, useRef, useEffect } from "react";
import { FaFilter } from "react-icons/fa"; 
import ReactMarkdown from "react-markdown";
import "./compare_doc.css";

const CompareDocumentComponent = ({ comparisonResult }) => {
  const [expandedSection, setExpandedSection] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const [selectedFilter, setSelectedFilter] = useState(null);
  const [sectionFilters, setSectionFilters] = useState({});
  const tableContainerRef = useRef(null);
  const [isHeaderSticky, setIsHeaderSticky] = useState(false);
  const [downloadError, setDownloadError] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [selectedCoordinates, setSelectedCoordinates] = useState(null);
  const [modalImage, setModalImage] = useState(null);
  const [doc1Filter, setDoc1Filter] = useState("ALL");
  const [doc2Filter, setDoc2Filter] = useState("ALL");
  const [docFilter, setDocFilter] = useState("ALL");
  const [showDoc1Dropdown, setShowDoc1Dropdown] = useState(false);
  const [showDoc2Dropdown, setShowDoc2Dropdown] = useState(false);

  const totalExactMatching = comparisonResult?.content?.total_status_counts?.EXACT_MATCHING || 0;
  const totalNewCount = comparisonResult?.content?.total_status_counts?.NEW || 0;
  const totalMissingCount = comparisonResult?.content?.total_status_counts?.MISSING || 0;
  const totalPartialMatching = comparisonResult?.content?.total_status_counts?.PARTIAL_MATCHING || 0;

  const doc1Name = `${comparisonResult?.content?.doc_1_name || "Doc1"}`;
  const doc2Name = `${comparisonResult?.content?.doc_2_name || "Doc2"}`;
  const excelBase64 = comparisonResult?.content?.excel_file || "";
  const pagesBase64 = comparisonResult?.content?.pages_base64 || {};

  const handleDoc1FilterChange = (event) => {
    setDoc1Filter(event.target.value);
    setShowDoc1Dropdown(false); 
  };

  const handleDoc2FilterChange = (event) => {
    setDoc2Filter(event.target.value);
    setShowDoc1Dropdown(false); 
  };
  const handleDocFilterChange = (e) => {
    setDocFilter(e.target.value);
    setShowDoc1Dropdown(false); 
  };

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
      const byteCharacters = atob(excelBase64);
      const byteNumbers = new Array(byteCharacters.length);
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNumbers);
      const blob = new Blob([byteArray], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });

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

  const isValidBase64Image = (base64String) => {
    return /^([A-Za-z0-9+/=]+\s*)+$/.test(base64String);
  };

  const handleImageClick = (docType, pageNum, coordinates) => {
    console.log("Clicked Page Number:", pageNum);
    
    if (!pageNum) {
        console.error("Page number is empty or undefined.");
        setModalImage(null);
        setSelectedCoordinates(null);
        setShowModal(true);
        return;
    }

    let pageData = null;
    if (docType === "doc1") {
        pageData = pagesBase64?.doc1_pages_base64?.find(page => page.page_num === pageNum);
    } else if (docType === "doc2") {
        pageData = pagesBase64?.doc2_pages_base64?.find(page => page.page_num === pageNum);
    }

    if (!pageData) {
        console.error("Base64 image not found for the given page number.");
        setModalImage(null);
        setSelectedCoordinates(null);
        setShowModal(true);
        return;
    }

    const base64ImageObj = pageData?.base64 || null;

    setModalImage(base64ImageObj);

    const { image_size, page_dimension } = pageData;
    if (!image_size || !page_dimension) {
        console.error("Image size or page dimension missing.");
        return;
    }

    const minImageSize = Math.min(image_size[0], image_size[1]); 
    const minPageDimension = Math.min(page_dimension.height, page_dimension.width); 

    const imageScaleFactor = minImageSize/minPageDimension;
    const scaleFactor = imageScaleFactor/2

    if (coordinates && coordinates.length === 4) {
        const x1 = coordinates[0]/scaleFactor ;
        const y1 = coordinates[1]/scaleFactor ;
        const x2 = coordinates[2]/scaleFactor ;
        const y2 = coordinates[3]/scaleFactor ;
      console.log("x1",x1 ,"x2",x2,"y1",y1,"y2",y2)
        const x3 = x1*imageScaleFactor ;
        const y3 = y1*imageScaleFactor ;
        const x4 = x2*imageScaleFactor ;
        const y4 = y2*imageScaleFactor;
        console.log("x3",x3 ,"x4",x4,"y3",y3,"y4",y4)
        setSelectedCoordinates({
            left: Math.min(x3, x4),
            top: Math.min(y3, y4),
            width: Math.abs(x4 - x3),
            height: Math.abs(y4 - y3),
        });
    } else {
        setSelectedCoordinates(null);
    }

    setShowModal(true);
};
 
  const handleImageClick1 = (image) => {
    setModalImage(image);
    setShowModal(true);
  };


  return (
    <div className="chat-compare-document">
      <div className="docName">
        <span>Document 1: {doc1Name || "Doc1"} Document 2: {doc2Name|| "Doc2"}</span>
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
    
    <FaFilter
      className="filter-icon"
      onClick={() => setShowDoc1Dropdown(!showDoc1Dropdown)}
      style={{ cursor: "pointer", marginRight: "10px" }}
    />
    {showDoc1Dropdown && (
      <div className="dropdown-menu">
        <select value={docFilter} onChange={handleDocFilterChange}>
          <option value="ALL">All</option>
          <option value="clause">Clause</option>
          <option value="not a clause">Not a Clause</option>
        </select>
      </div>
    )}

        </div>
        <div className="statistics-container">
          <button className={`stat exact-stat ${selectedFilter === "SAME" ? "active-filter" : ""}`} onClick={() => handleFilterClick("SAME")}>
            Same: {comparisonResult?.content?.total_status_counts?.SAME || 0}
          </button>
          <button className={`stat partial-stat ${selectedFilter === "DIFFERENT" ? "active-filter" : ""}`} onClick={() => handleFilterClick("DIFFERENT")}>
          Different: {comparisonResult?.content?.total_status_counts?.DIFFERENT || 0}
          </button>
          <button className={`stat missing-stat ${selectedFilter === "MISSING" ? "active-filter" : ""}`} onClick={() => handleFilterClick("MISSING")}>
            Missing: {comparisonResult?.content?.total_status_counts?.MISSING || 0}
          </button>
          <button className={`stat new-stat ${selectedFilter === "NEW" ? "active-filter" : ""}`} onClick={() => handleFilterClick("NEW")}>
            New: {comparisonResult?.content?.total_status_counts?.NEW || 0}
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
                <button className={`stat exact-match ${sectionFilters[index] === "SAME" ? "active-filter" : ""}`} onClick={(e) => { e.stopPropagation(); handleSectionFilterClick(index, "SAME"); }}>
                  Same: {section.SAME}
                </button>
                <button className={`stat partial-match ${sectionFilters[index] === "DIFFERENT" ? "active-filter" : ""}`} onClick={(e) => { e.stopPropagation(); handleSectionFilterClick(index, "DIFFERENT"); }}>
                  Different: {section.DIFFERENT}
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
                      <th style={{ position: "relative" }}>
              <span>{doc1Name || "Doc1"}</span>
             
            </th>

            <th style={{ position: "relative" }}>
              <span>{doc2Name || "Doc2"}</span>
            </th>
                      <th>Status</th>
                      <th>Description</th>
                      <th>string matching similarity score </th>                   
                    </tr>
                  </thead>
                  <tbody>
                  {section.clauses
                        ?.filter((clause) => 
                          (!selectedFilter || clause.status === selectedFilter) && 
                          (!sectionFilters[index] || clause.status === sectionFilters[index]) &&
                          (
                            docFilter === "ALL" ||
                            clause.doc1_clause_type?.toLowerCase() === docFilter.toLowerCase() ||
                            clause.doc2_clause_type?.toLowerCase() === docFilter.toLowerCase()
                          )
                        )
                      .map((clause, clauseIndex) => (
                        <tr key={clauseIndex}>
                          <td>{clause.Id}</td>
                          <td className="clickable-cell">
                          {clause.doc1_image && clause.doc1_image.trim() !== "" ? (
                            <img
                              src={`data:image/png;base64,${clause.doc1_image}`}
                              alt="Doc 1 Clause"
                              className="clause-image"
                              onClick={() => handleImageClick1(`${clause.doc1_image}`)}
                            />
                          ) : (
                            <span
                              onClick={() => handleImageClick("doc1", clause.doc1_page_num, clause.doc1_bb)}
                              style={clause.header_flag === "BOLD" ? { fontWeight: "bold", fontSize: "16px" } : {}}
                            
                              >
                              <ReactMarkdown>{clause.doc1_clause || ""}</ReactMarkdown>
                            </span>
                          
                          )}
                        </td>

                        <td className="clickable-cell">
                          {clause.doc2_image && clause.doc2_image.trim() !== "" ? (
                            <img
                              src={`data:image/png;base64,${clause.doc2_image}`}
                              alt="Doc 2 Clause"
                              className="clause-image"
                              onClick={() => handleImageClick1(`${clause.doc2_image}`)}
                            />
                          ) : (
                            <span
                              onClick={() => handleImageClick("doc2", clause.doc2_page_num, clause.doc2_bb)}
                              style={clause.header_flag === "BOLD" ? { fontWeight: "bold", fontSize: "16px" } : {}}
                              >
                          <ReactMarkdown>{clause.doc2_clause || ""}</ReactMarkdown>
                          </span>
                          )}
                        </td>


                          <td>{clause.status}</td>

                          <td>
                            {clause.summary && (
                              <div>
                                <strong>Summary:</strong>
                                <ul>
                                  {Array.isArray(clause.summary) ? (
                                    clause.summary.map((point, i) => (
                                      <li key={i}>
                                        <ReactMarkdown>{point}</ReactMarkdown>
                                      </li>
                                    ))
                                  ) : (
                                    <li>
                                      <ReactMarkdown>{clause.summary}</ReactMarkdown>
                                    </li>
                                  )}
                                </ul>
                              </div>
                            )}

                        {clause.details && (
                            <div>
                              <strong>Details:</strong>
                              <ul>
                                {Array.isArray(clause.details) ? (
                                  clause.details.map((point, i) => (
                                    <li key={i}>
                                      <ReactMarkdown>{point}</ReactMarkdown>
                                    </li>
                                  ))
                                ) : (
                                  <li>
                                    <ReactMarkdown>{clause.details}</ReactMarkdown>
                                  </li>
                                )}
                              </ul>
                            </div>
                          )}
                          </td>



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
       {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-content-doc-comparison" onClick={(e) => e.stopPropagation()}>
            <button className="close-modal-compare" onClick={() => setShowModal(false)}>✖</button>
            <div className="image-container">
            {modalImage ? (
          <>
              <img src={isValidBase64Image(modalImage) ? `data:image/png;base64,${modalImage}`: "/default-image.png"} alt="Highlighted" className="highlighted-image" />
              {selectedCoordinates && (
                <div
                  className="highlight-box"
                  style={{
                    left: `${selectedCoordinates.left}px`,
                    top: `${selectedCoordinates.top}px`,
                    width: `${selectedCoordinates.width}px`,
                    height: `${selectedCoordinates.height}px`,
                  }}
                />
              )}
              </>
        ) : (
          <p className="no-reference-message">No reference document found</p>
        )}
            </div>
          </div>
        </div>
      )} 
     
    </div>
  );
};

export default CompareDocumentComponent;

