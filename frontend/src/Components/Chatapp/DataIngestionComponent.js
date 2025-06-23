import React from "react";
import styles from "./DataIngestionComponent.module.css";

const DataIngestionComponent = ({ onClose }) => {
  // Function to handle data ingestion API call
  const handleDataIngestionClick = async () => {
    try {
      const response = await fetch("/data_ingestion", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP Error: ${response.status}`);
      }

      const data = await response.json();

      if (data.status === "success") {
        alert("Data Ingestion Started.!");
      } else {
        throw new Error(data.message || "Unknown error occurred.");
      }
    } catch (error) {
      console.error("Error during data ingestion:", error.message);
      alert(`An error occurred: ${error.message}`);
    } finally {
      if (onClose) {
        onClose(); // Close the modal after API call
      }
    }
  };

  return (
    <div className={styles.dataIngestionOverlay}>
      <div className={styles.dataIngestionModal}>
        <h2>Confirm Data Ingestion</h2>
        <p>Are you sure you want to ingest the data?</p>
        <div className={styles.dataIngestionButtons}>
          <button className={styles.cancelButton} onClick={onClose}>
            Cancel
          </button>
          <button className={styles.confirmButton} onClick={handleDataIngestionClick}>
            Confirm
          </button>
        </div>
      </div>
    </div>
  );
};

export default DataIngestionComponent;


















