import React, { useState, useEffect } from "react";

const ReportList = () => {
  const [reports, setReports] = useState([]);

  useEffect(() => {
    const fetchReports = async () => {
      try {
        const response = await fetch("/report_list");
        const data = await response.json();
        setReports(data.reports);
      } catch (error) {
        console.error("Error fetching reports:", error);
      }
    };

    fetchReports();
  }, []); // Empty dependency array ensures useEffect runs only once on component mount

  return (
    <div>
      <ul>
        {Object.keys(reports).map((reportKey) => (
          <li key={reportKey}>
            <h6>{reports[reportKey].title}</h6>
            {/* Add more details based on your report structure */}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default ReportList;

