import React, { useEffect, useState } from 'react';
import axios from 'axios';
import './RegulatorDetails.css';

const RegulatorDetails = ({ regulatorName, onShowMissing, onShowInvalid }) => {
  const [details, setDetails] = useState([]);
   const [loading, setLoading] = useState(true);
      const [error, setError] = useState(false);

  useEffect(() => {
    setLoading(true);
        setError(false);
        axios.get(`/api/regulators/completeness/${regulatorName.toLowerCase()}`)

    // axios.get(/api/regulators/completeness/${regulatorName.toLowerCase()})
      .then(response => {
        if (response.status === 200 && response.data.regulator_completeness) {
          setDetails(response.data.regulator_completeness);
        } else {
          setError(true);
        }
      })
      .catch(() => setError(true))
        .finally(() => setLoading(false));
  }, [regulatorName]);

    return (
      <div className="regulator-details-container">
        <div className="regulator-box">Regulator: {regulatorName}</div>
        <h3>Document Completeness Details</h3>
        {loading ? (
    <div className="centered-spinner">
      <div className="spinner" />
    </div>
  ) : error || !details.length ? (
    <div className="centered-message">No data found.</div>
  ) : (
    <div className="scrollable-table">
        <table className="details-table">
          <thead>
            <tr>
              <th>Regulator Document Type</th>
              <th>No. of valid doc on website</th>
              <th>No. of successfully pulled data</th>
              <th>No. of successfully ingested pulled data</th>
              <th>Details of latest document</th>
            </tr>
          </thead>
          <tbody>
            {details.map((doc, index) => (
              <tr key={index}>
                <td>{doc.regulator_document_type.toUpperCase()}</td>
                <td>{doc.no_valid_doc_on_website}</td>
                <td>
                  {doc.no_pulled_data_successfully}
                  <br />
                  <button className="details-btn" onClick={onShowMissing}>
                    Details of missing docs
                  </button>
                </td>
                <td>
                  {doc.no_successfully_ingested_pulled_data}
                  <br />
                  <button className="details-btn" onClick={onShowInvalid}>
                    Details of missing docs
                  </button>
                </td>
                <td>
                  {doc.latest_doc_meta ? (
                    <>
                      <strong>Subject:</strong> {doc.latest_doc_meta.subject}<br />
                      <strong>Date:</strong> {doc.latest_doc_meta.date}<br />
                      {doc.latest_doc_meta.html_link && (
                        <a href={doc.latest_doc_meta.html_link} target="_blank" rel="noreferrer">
                          View Document
                        </a>
                      )}
                    </>
                  ) : (
                    <>No details available</>
                  )}
                </td>

              </tr>
            ))}
          </tbody>
        </table>
        </div>
          )}
      </div>
    );
  }


export default RegulatorDetails;