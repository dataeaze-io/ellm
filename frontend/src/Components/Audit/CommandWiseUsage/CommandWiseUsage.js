import React from "react";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";
import { saveAs } from "file-saver";
import * as XLSX from "@e965/xlsx";
import { FaDownload } from "react-icons/fa"; // Importing the download icon
import "./CommandWiseUsage.css";

const generateColor = (index) => {
  const colors = [
    "#8884d8",
    "#82ca9d",
    "#ffc658",
    "#ff8042",
    "#ff7300",
    "#66cdaa",
    "#db7093",
    "#6a5acd",
  ];
  return colors[index % colors.length];
};

const getDisplayName = (command) => {
  return command === "action" ? "Checklist" : command.charAt(0).toUpperCase() + command.slice(1);
};

const CommandWiseUsage = ({ commandUsage, user_count, excelBase64 }) => {
  const data =
    commandUsage.length > 0
      ? commandUsage
      : [{ command: "No commands available", usage_count: 0 }];

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="audit-custom-tooltip">
          <p>{`Command: ${getDisplayName(data.command)}`}</p>
          <p>{`Usage Count: ${data.usage_count}`}</p>
        </div>
      );
    }
    return null;
  };

  // Function to handle Excel download
  const handleDownload = () => {
    if (!excelBase64) {
      alert("No file data available for download.");
      return;
    }
    const link = document.createElement("a");
    link.href = `data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,${excelBase64}`;
    link.download = "command_usage.xlsx";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="audit-command-usage">
      <div className="command-header">
        {/* Left Placeholder */}
        <div className="header-placeholder"></div>

        {/* Centered Title */}
        <h2>Command Wise Usage</h2>

        {/* Right Download Icon */}
        <div
          className="download-icon"
          onClick={handleDownload}
          title="Download Excel"
          aria-label="Download Excel"
          role="button"
          tabIndex={0}
          onKeyPress={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              handleDownload();
            }
          }}
        >
          <FaDownload size={20} color="#0000FF" />
        </div>
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <PieChart>
          <Pie
            data={data}
            dataKey="usage_count"
            nameKey="command"
            cx="50%"
            cy="50%"
            outerRadius={120}
            label
          >
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={generateColor(index)} />
            ))}
          </Pie>
          <Tooltip content={<CustomTooltip />} />
        </PieChart>
      </ResponsiveContainer>
      <div className="audit-legend">
        {data.map((entry, index) => (
          <div key={entry.command} className="audit-legend-item">
            <span
              className="audit-legend-color"
              style={{ backgroundColor: generateColor(index) }}
            />
            {getDisplayName(entry.command)}
          </div>
        ))}
      </div>
    </div>
  );
};

export default CommandWiseUsage;
