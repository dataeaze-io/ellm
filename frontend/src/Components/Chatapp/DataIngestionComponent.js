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

      const data = await response.json();

      if (response.ok) {
        switch (data.status) {
          case "success":
            alert("Data ingestion has started successfully.");
            break;
          case "already_ingested":
            alert("Data has already been ingested. No further action needed.");
            break;
          case "failed":
            alert("Something went wrong while processing your request. Please try again later.");
            break;
          default:
            alert("Unknown response received from the server.");
        }
      } else {
        alert("Server error occurred. Please try again later.");
      }
    } catch (error) {
      console.error("Error during data ingestion:", error.message);
      alert("A network error occurred. Please check your connection and try again.");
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
