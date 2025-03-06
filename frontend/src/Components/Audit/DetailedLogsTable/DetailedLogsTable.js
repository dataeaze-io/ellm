import React from "react";
import Paper from "@mui/material/Paper";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TablePagination from "@mui/material/TablePagination";
import TableRow from "@mui/material/TableRow";
import Button from "@mui/material/Button";
import Toolbar from "@mui/material/Toolbar";
import { SaveAlt } from "@mui/icons-material";
import "./DetailedLogsTable.css";

const columns = [
  { id: "username", label: "User", minWidth: 170, align: "center" },
  { id: "lob", label: "LOB", minWidth: 170, align: "center" },
  { id: "command", label: "Command", minWidth: 170, align: "center" },
  { id: "regulator", label: "Regulator", minWidth: 170, align: "center" },
  { id: "details", label: "Details", minWidth: 300, align: "left" },
  { id: "timestamp", label: "Date & Time", minWidth: 170, align: "center" }, // Updated column name
];

export default function DetailedLogsTable({
  logs = [],
  totalCount = 0,
  page = 0,
  rowsPerPage = 10,
  onPageChange,
  onRowsPerPageChange,
  excelBase64, // Base64 from API Response
}) {

  // Function to trigger Excel download
  const handleDownloadExcel = () => {
    if (!excelBase64) {
      alert("No Excel file available for download.");
      return;
    }

    // Convert Base64 to Blob
    const byteCharacters = atob(excelBase64);
    const byteNumbers = new Uint8Array(byteCharacters.length);
    for (let i = 0; i < byteCharacters.length; i++) {
      byteNumbers[i] = byteCharacters.charCodeAt(i);
    }
    const blob = new Blob([byteNumbers], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });

    // Create download link
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "detailed_logs.xlsx"; // Filename
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };
  
  // Prepare rows for display
  const rows = logs.map((log) => {
    const parameter = log?.parameter || {};
    let detailsContent = [];

    try {
      if (typeof parameter === "object" && parameter !== null) {
        Object.entries(parameter).forEach(([key, value]) => {
          if (key === "Subject") {
            const subjects = Array.isArray(value)
              ? value.map((item) => Object.values(item)[0])
              : [value];

            detailsContent.push(
              <div key={key}>
                <strong>{key}: </strong>
                {subjects.join(", ")}
              </div>
            );
          } else if (key !== "Document URL") {
            detailsContent.push(
              <div key={key}>
                <strong>{key}: </strong>
                {Array.isArray(value) ? value.join(", ") : value}
              </div>
            );
          }
        });
      } else {
        detailsContent = <div>N/A</div>;
      }
    } catch (error) {
      console.error("Error processing log details:", error);
      detailsContent = <div style={{ color: "red" }}>Error loading details</div>;
    }

    return {
      username: log?.username || "N/A",
      lob: log?.lob || "N/A",
      command: log?.command || "N/A",
      regulator: log?.regulator || "N/A",
      details: detailsContent,
      timestamp: log?.timestamp || "N/A",
    };
  });

  // Define the base rowsPerPageOptions
  const baseRowsPerPageOptions = [10, 25, 50, 100];

  // Dynamically add totalCount to rowsPerPageOptions if it's not already included and valid
  let customRowsPerPageOptions = baseRowsPerPageOptions.filter(option => option <= totalCount);

    // If totalCount is greater than zero and is not one of the base options,
    // push an object so that the option displays "All" instead of the numeric value.
    if (totalCount > 0 && !baseRowsPerPageOptions.includes(totalCount)) {
      customRowsPerPageOptions.push({ label: "All", value: totalCount });
    }

    // Map numeric options to numbers (leave objects intact) and filter any invalid entries.
    customRowsPerPageOptions = customRowsPerPageOptions
      .map((option) => (typeof option === "object" ? option : Number(option)))
      .filter((option) =>
        typeof option === "object" ? true : !isNaN(option) && option > 0
      );

    // If no options are available and totalCount is greater than zero, default to "All"
    if (customRowsPerPageOptions.length === 0 && totalCount > 0) {
      customRowsPerPageOptions = [{ label: "All", value: totalCount }];
    }


  return (
    <Paper sx={{ width: "100%", overflow: "hidden" }}>
      <Toolbar sx={{ display: "flex", justifyContent: "space-between", paddingLeft: 2, paddingRight: 1 }}>
        <div></div>
        <Button
          variant="contained"
          color="primary"
          startIcon={<SaveAlt />}
          onClick={handleDownloadExcel} // Trigger download
        >
          Export to Excel
        </Button>
      </Toolbar>
  
      {/* Table Container */}
      <TableContainer sx={{ maxHeight: 440 }}>
        <Table stickyHeader aria-label="detailed logs table">
          <TableHead>
            <TableRow>
              {columns.map((columns) => (
                <TableCell
                  key={columns.id}
                  style={{ minWidth: columns.minWidth }}
                  align={columns.align}
                >
                  {columns.label}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={columns.length} align={columns.align}>
                  No logs available.
                </TableCell>
              </TableRow>
            ) : (
              rows.map((row, index) => (
                <TableRow hover role="checkbox" tabIndex={-1} key={index}>
                  {columns.map((columns) => {
                    const value = row[columns.id];
                    return (
                      <TableCell key={columns.id} align={columns.align}>
                        {value}
                      </TableCell>
                    );
                  })}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>
  
      {/* Pagination */}
      {customRowsPerPageOptions.length > 0 && (
        <TablePagination
          rowsPerPageOptions={customRowsPerPageOptions}
          labelRowsPerPage="Rows per page:"
          labelDisplayedRows={({ from, to, count }) =>
            rowsPerPage !== totalCount
              ? `${from}-${to} of ${count}`
              : `1-${count} of ${count}`
          }
          component="div"
          count={totalCount}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={onPageChange}
          onRowsPerPageChange={onRowsPerPageChange}
          // Disable the next and previous buttons when all rows are displayed
          nextIconButtonProps={{ disabled: rowsPerPage === totalCount }}
          backIconButtonProps={{ disabled: rowsPerPage === totalCount }}
        />
      )}
    </Paper>
  );
}