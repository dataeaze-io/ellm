

// import React from "react";
// import styles from "./DataIngestionComponent.module.css";
// import { ToastContainer, toast } from 'react-toastify';
// import 'react-toastify/dist/ReactToastify.css';

// const DataIngestionComponent = ({ onClose }) => {
//   // Function to handle data ingestion API call
//   const handleDataIngestionClick = async () => {
//     try {
//       const response = await fetch("/data_ingestion", {
//         method: "POST",
//         headers: {
//           "Content-Type": "application/json",
//         },
//       });
//       toast.pending("Data Ingestion in Progres")

//       const data = await response.json();

//       if (data.status === "success") {
//         // alert("Data Ingestion Successful!");
//         toast.success("Data Ingestion Successful!")
//       } else {
//         throw new Error(data.message);
//       }
//     } catch (error) {
//       console.error("Error during data ingestion:", error);
//       alert("An error occurred during data ingestion.");
//     }

//     onClose(); // Close the modal after API call
//   };

//   return (
//     <div className={styles.dataIngestionOverlay}>
//       <div className={styles.dataIngestionModal}>
//         <h2>Confirm Data Ingestion</h2>
//         <p>Are you sure you want to ingest the data?</p>
//         <div className={styles.dataIngestionButtons}>
//           <button className={styles.cancelButton} onClick={onClose}>
//             Cancel
//           </button>
//           <button className={styles.confirmButton} onClick={handleDataIngestionClick}>
//             Confirm
//           </button>
//         </div>
//       </div>
//     </div>
//   );
// };

// export default DataIngestionComponent;
















// import React from "react";
// import styles from "./DataIngestionComponent.module.css";

// const DataIngestionComponent = ({ onClose }) => {
//   // Function to handle data ingestion API call
//   const handleDataIngestionClick = async () => {
//     try {
//       const response = await fetch("/data_ingestion", {
//         method: "POST",
//         headers: {
//           "Content-Type": "application/json",
//         },
//       });

//       const data = await response.json();

//       if (data.status === "success") {
//         // alert("Data Ingestion Successful!");
//         alert("Data Ingestion Successful!")
//       } else {
//         throw new Error(data.message);
//       }
//     } catch (error) {
//       console.error("Error during data ingestion:", error);
//       alert("An error occurred during data ingestion.");
//     }

//     onClose(); // Close the modal after API call
//   };

//   return (
//     <div className={styles.dataIngestionOverlay}>
//       <div className={styles.dataIngestionModal}>
//         <h2>Confirm Data Ingestion</h2>
//         <p>Are you sure you want to ingest the data?</p>
//         <div className={styles.dataIngestionButtons}>
//           <button className={styles.cancelButton} onClick={onClose}>
//             Cancel
//           </button>
//           <button className={styles.confirmButton} onClick={handleDataIngestionClick}>
//             Confirm
//           </button>
//         </div>
//       </div>
//     </div>
//   );
// };

// export default DataIngestionComponent;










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
        alert("Data Ingestion Successful!");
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











































// import React, { useState } from "react";
// import styles from "./DataIngestionComponent.module.css";
// import { ToastContainer, toast } from "react-toastify";
// import "react-toastify/dist/ReactToastify.css";

// const DataIngestionComponent = ({ onClose }) => {
//   const [isPolling, setIsPolling] = useState(false);

//   const handleDataIngestionClick = async () => {
//     try {
//       // Trigger data ingestion
//       const response = await fetch("/data_ingestion", {
//         method: "POST",
//         headers: {
//           "Content-Type": "application/json",
//         },
//       });
//       const startData = await response.json();

//       if (startData.status === "started") {
//         toast.info("Data ingestion started...");
//         setIsPolling(true);
//         onClose(); // Close the modal immediately
//         setTimeout(pollIngestionStatus, 2 * 60 * 1000); // Start polling for status updates after 2 minutes
//       } else {
//         toast.error("Failed to start data ingestion.");
//       }
//     } catch (error) {
//       console.error("Error during data ingestion:", error);
//       toast.error("An error occurred during data ingestion.");
//       onClose();
//     }
//   };

//   const pollIngestionStatus = async () => {
//     try {
//       const statusResponse = await fetch("/data_ingestion_status");
//       const statusData = await statusResponse.json();

//       if (statusData.status === "in_progress") {
//         toast.info("Data ingestion is in progress...");
//         setTimeout(pollIngestionStatus, 2 * 60 * 1000); // Poll every 2 minutes
//       } else if (statusData.status === "success") {
//         toast.success("Data ingestion completed successfully!");
//         setIsPolling(false);
//       } else if (statusData.status === "failed") {
//         toast.error(`Data ingestion failed: ${statusData.message}`);
//         setIsPolling(false);
//       }
//     } catch (error) {
//       console.error("Error polling data ingestion status:", error);
//       toast.error("Failed to fetch data ingestion status.");
//       setIsPolling(false);
//     }
//   };

//   return (
//     <div className={styles.dataIngestionOverlay}>
//       <div className={styles.dataIngestionModal}>
//         <h2>Confirm Data Ingestion</h2>
//         <p>Are you sure you want to ingest the data?</p>
//         <div className={styles.dataIngestionButtons}>
//           <button className={styles.cancelButton} onClick={onClose} disabled={isPolling}>
//             Cancel
//           </button>
//           <button className={styles.confirmButton} onClick={handleDataIngestionClick} disabled={isPolling}>
//             Confirm
//           </button>
//         </div>
//       </div>
//       <ToastContainer />
//     </div>
//   );
// };

// export default DataIngestionComponent;













