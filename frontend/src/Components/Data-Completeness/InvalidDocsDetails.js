import React, { useEffect, useState } from 'react';
import axios from 'axios';
import './RegulatorDetails.css';

const InvalidDocsList = ({ regulatorName }) => {

    const [docs, setDocs] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);
  
    useEffect(() => {
        setLoading(true);
        setError(false);
        axios.get(`/api/regulators/invalids/${regulatorName.toLowerCase()}`)

    //   axios.get(/api/regulators/invalids/${regulatorName.toLowerCase()})
        .then(response => {
            if (response.status === 200 && response.data.invalid_data) {
                setDocs(response.data.invalid_data || []);
              } else {
                setError(true);
              }
        })
        .catch(() => setError(true))
        .finally(() => setLoading(false));
    }, [regulatorName]);

  return (
    <div className="sub-table-container">
  <h3>Invalid Documents</h3>

  {loading ? (
    <div className="centered-spinner">
      <div className="spinner" />
    </div>
  ) : error || !docs.length ? (
    <div className="centered-message">No data found.</div>
  ) : (
    <div className="scrollable-table">
    <table className="details-table">
      <thead>
        <tr>
          <th>Document Type</th>
          <th>Subject</th>
          <th>HTML Link</th>
          <th>Invalid Reason</th>
        </tr>
      </thead>
      <tbody>
        {docs.map((doc, index) => (
          <tr key={index}>
            <td>{doc.regulator_document_type}</td>
            <td>{doc.subject}</td>
            <td>
              <a href={doc.html_link} target="_blank" rel="noreferrer">
                View Document
              </a>
            </td>
            <td>{doc.invalid_reason}</td>
          </tr>
        ))}
      </tbody>
    </table>
    </div>
  )}
</div>
  );
}

export default InvalidDocsList;