// import "bootstrap/dist/css/bootstrap.min.css";
import React, { useState, useEffect, useCallback, useRef } from "react";
import Plot from "react-plotly.js";
import { DataGrid, GridToolbarExport } from "@mui/x-data-grid";
import "./GraphComponent.css";
import html2canvas from "html2canvas";
import { jsPDF } from "jspdf";
import { useMediaQuery } from "react-responsive";
import { responsiveProperty } from "@mui/material/styles/cssUtils";

const GraphComponent = ({ data }) => {
  console.log(data, "component getting data");
  const [xAxis, setXAxis] = useState(Object.keys(data[0])[0]);
  const [yAxis, setYAxis] = useState(
    Object.keys(data[0])[Object.keys(data[0]).length - 1]
  );
  const [graphType, setGraphType] = useState("bar");
  const [graphData, setGraphData] = useState([]);
  const [layout, setLayout] = useState({});
  const isMediumScreen = useMediaQuery({ maxWidth: 1800 });

  const orderDates = data.map((item) => item[xAxis]);
  const yAxisData = data.map((item) => item[yAxis]);

  const columns = Object.keys(data[0]).map((column) => ({
    field: column,
    headerName: column,
    width: 150,
  }));

  const determineGraphType = useCallback(() => {
    const isXAxisNumeric = typeof data[0][xAxis] === "number";
    const isYAxisNumeric = typeof data[0][yAxis] === "number";

    const xIsDate =
      typeof data[0][xAxis] === "string" &&
      !!data[0][xAxis].match(/^\d{4}-\d{2}-\d{2}$/);
    const yIsDate =
      typeof data[0][yAxis] === "string" &&
      !!data[0][yAxis].match(/^\d{4}-\d{2}-\d{2}$/);

    if (isXAxisNumeric && isYAxisNumeric) {
      return "scatter";
    } else if (!isXAxisNumeric && isYAxisNumeric) {
      return "bar";
    } else if (isXAxisNumeric && !isYAxisNumeric) {
      return "bar";
    } else if (xIsDate && yIsDate) {
      //      return "line";
      return "scatter";
    } else if (!isXAxisNumeric && !isYAxisNumeric) {
      return "scatter";
    } else {
      return "bar";
    }
  }, [xAxis, yAxis, data]);

  useEffect(() => {
    const autoSelectedGraphType = determineGraphType();
    setGraphType(autoSelectedGraphType);
  }, [xAxis, yAxis, determineGraphType, data]);

  useEffect(() => {
    // Update graphData and layout when xAxis or yAxis changes
    const updatedGraphData = [
      {
        x: data.map((item) => item[xAxis]),
        y: data.map((item) => item[yAxis]),
        type: graphType,
        mode: "markers",
        marker: {
          color: graphType === "bar" ? "blue" : "red",
        },
      },
    ];

    const updatedLayout = {
      dragmode: "pan",

      autosize: true,
      width: isMediumScreen ? 700 : 1000,

      title: `Graph of ${xAxis} vs. ${yAxis}`,
      xaxis: {
        title: xAxis,
        automargin: true,
      },
      yaxis: {
        title: yAxis,
        automargin: true,
      },
    };

    setGraphData(updatedGraphData);
    setLayout(updatedLayout);
  }, [xAxis, yAxis, graphType, data]);

  const options = Object.keys(data[0]).map((key) => (
    <option key={key} value={key}>
      {key}
    </option>
  ));

  const graphTypes = [
    "bar",
    //    "line",
    "scatter",
    "box",
    "histogram",
    "histogram2d",
    ,
    "histogram2dcontour",
    //        'scatter'
    //        , 'box', 'histogram', 'pie',
    //        'heatmap', 'contour', 'scatter3d', 'surface', 'mesh3d',
    //        'scatterpolar', 'scattergeo', 'choropleth', 'scattermapbox',
    //        'scattergl', 'parcoords', 'scatterternary', 'funnel', 'ohlc',
    //        'candlestick', 'scatterpolargl', 'scattercarpet', 'contourcarpet',
    //        , 'scattergl', 'scatter3d',
    //        'scattergl', 'scattergl', 'scattergl', 'scattergl'
    //     Add more graph types as needed
  ];

  const isGraphReady = xAxis && yAxis;

  // Show only the first 5 rows by default
  const defaultRowsToShow = 100;
  const initialRows = data.slice(0, defaultRowsToShow);

  const rowsWithId = data.map((row, index) => ({
    id: index + 1,
    ...row,
  }));
  const downloadRef = useRef(null);

  useEffect(() => {
    if (downloadRef.current) {
      downloadRef.current.click();
    }
  }, [graphData]);

  const downloadPDF = async () => {
    try {
      const graphContainer = document.getElementById("graph-container");
      if (!graphContainer) {
        throw new Error("Graph container not found.");
      }

      const canvas = await html2canvas(graphContainer);
      const dataUrl = canvas.toDataURL();

      const pdf = new jsPDF();
      pdf.addImage(dataUrl, "PNG", 0, 0, 210, 297);

      // Save the PDF
      pdf.save("graph.pdf");
    } catch (error) {
      console.error("Error during PDF generation:", error.message);
      console.error(error);
    }
  };

  //
  //  return (
  //    <div className="container mt-4" id="export-container">
  //      <div className="row mt-4">
  //        <div className="col">
  //          <h3>Data Frame Table</h3>
  //          <div
  //            className="table-responsive"
  //            style={{ maxHeight: "100%", maxWidth: "100%" }}
  //          >
  //            {/* <table className="table table-bordered table-striped">
  //              <thead className="thead-dark">
  //                <tr>
  //                  {Object.keys(data[0]).map((column) => (
  //                    <th key={column}>{column}</th>
  //                  ))}
  //                </tr>
  //              </thead>
  //              <tbody>
  //                {initialRows.map((row, index) => (
  //                  <tr key={index}>
  //                    {Object.values(row).map((value, colIndex) => (
  //                      <td key={colIndex}>{value}</td>
  //                    ))}
  //                  </tr>
  //                ))}
  //              </tbody>
  //            </table> */}
  //            <div style={{ height: "100%", width: "100%", paddingBottom: "8%" }}>
  //              <DataGrid
  //                rows={rowsWithId}
  //                columns={columns}
  //                pageSize={10}
  //                rowsPerPageOptions={[10, 20, 50]}
  //                components={{
  //                  Toolbar: GridToolbarExport,
  //                }}
  //                getRowId={(row) => row.id}
  //                className="tableDatagrid"
  //                autoHeight
  //              />
  //            </div>
  //          </div>
  //        </div>
  //      </div>
  //
  //      <div className="row">
  //        <div className="col">
  //          <label className="form-label">X-Axis:</label>
  //          <select
  //            value={xAxis}
  //            onChange={(e) => setXAxis(e.target.value)}
  //            className="form-select"
  //          >
  //            {options}
  //          </select>
  //        </div>
  //
  //        <div className="col">
  //          <label className="form-label">Y-Axis:</label>
  //          <select
  //            value={yAxis}
  //            onChange={(e) => setYAxis(e.target.value)}
  //            className="form-select"
  //          >
  //            {options}
  //          </select>
  //        </div>
  //
  //        <div className="col">
  //          <label className="form-label">Graph Type:</label>
  //          <select
  //            value={graphType}
  //            onChange={(e) => setGraphType(e.target.value)}
  //            className="form-select"
  //          >
  //            {graphTypes.map((type) => (
  //              <option key={type} value={type}>
  //                {type.charAt(0).toUpperCase() + type.slice(1)}
  //              </option>
  //            ))}
  //          </select>
  //        </div>
  //      </div>
  //
  //      {isGraphReady && (
  //        <div className="row mt-4" id="graph-container">
  //          <div className="col">
  //            <Plot data={graphData} layout={layout} />
  //          </div>
  //        </div>
  //      )}
  //      <div className="row mt-4">
  //        <div className="col">
  //          <button className="btn btn-primary" onClick={downloadPDF}>
  //            Download as PDF
  //          </button>
  //        </div>
  //      </div>
  //    </div>
  //  );
  //};
  //
  //export default GraphComponent;
  //   return (
  //     <div className="container mt-4 " id="export-container">
  //       <div className="row mt-4">
  //         <div className="col">
  //           <h3>Data Frame Table</h3>
  //           <div
  //             className="table-responsive"
  //             style={{ maxHeight: "100%", maxWidth: "100%" }}
  //           >
  //             {/* <table className="table table-bordered table-striped">
  //               <thead className="thead-dark">
  //                 <tr>
  //                   {Object.keys(data[0]).map((column) => (
  //                     <th key={column}>{column}</th>
  //                   ))}
  //                 </tr>
  //               </thead>
  //               <tbody>
  //                 {initialRows.map((row, index) => (
  //                   <tr key={index}>
  //                     {Object.values(row).map((value, colIndex) => (
  //                       <td key={colIndex}>{value}</td>
  //                     ))}
  //                   </tr>
  //                 ))}
  //               </tbody>
  //             </table> */}
  //             <div style={{ height: "100%", width: "100%", paddingBottom: "8%" }}>
  //               <DataGrid
  //                 rows={rowsWithId}
  //                 columns={columns}
  //                 pageSize={10}
  //                 rowsPerPageOptions={[10, 20, 50]}
  //                 components={{
  //                   Toolbar: GridToolbarExport,
  //                 }}
  //                 getRowId={(row) => row.id}
  //                 className="tableDatagrid"
  //                 autoHeight
  //               />
  //             </div>
  //           </div>
  //         </div>
  //       </div>

  //       <div className="row">
  //         <div className="col">
  //           <label className="form-label">X-Axis:</label>
  //           <select
  //             value={xAxis}
  //             onChange={(e) => setXAxis(e.target.value)}
  //             className="form-select"
  //           >
  //             {options}
  //           </select>
  //         </div>

  //         <div className="col">
  //           <label className="form-label">Y-Axis:</label>
  //           <select
  //             value={yAxis}
  //             onChange={(e) => setYAxis(e.target.value)}
  //             className="form-select"
  //           >
  //             {options}
  //           </select>
  //         </div>

  //         <div className="col">
  //           <label className="form-label">Graph Type:</label>
  //           <select
  //             value={graphType}
  //             onChange={(e) => setGraphType(e.target.value)}
  //             className="form-select"
  //           >
  //             {graphTypes.map((type) => (
  //               <option key={type} value={type}>
  //                 {type.charAt(0).toUpperCase() + type.slice(1)}
  //               </option>
  //             ))}
  //           </select>
  //         </div>
  //       </div>

  //       {isGraphReady && (
  //         <div className="row align-items-center" id="graph-container">
  //           <div className="col align-items-center">
  //             <Plot data={graphData} layout={layout} />
  //           </div>
  //         </div>
  //       )}
  //     </div>
  //   );
  // };

  // export default GraphComponent;

  return (
    <div className="container mt-4" id="export-container">
      <div className="row mt-4">
        <div className="col">
          <h3>Data Frame Table</h3>
          <div
            className="table-responsive"
            style={{ maxHeight: "100%", maxWidth: "100%" }}
          >
            {/* <table className="table table-bordered table-striped">
            <thead className="thead-dark">
              <tr>
                {Object.keys(data[0]).map((column) => (
                  <th key={column}>{column}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {initialRows.map((row, index) => (
                <tr key={index}>
                  {Object.values(row).map((value, colIndex) => (
                    <td key={colIndex}>{value}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table> */}
            <div style={{ height: "100%", width: "100%", paddingBottom: "8%" }}>
              <DataGrid
                rows={rowsWithId}
                columns={columns}
                pageSize={10}
                rowsPerPageOptions={[10, 20, 50]}
                components={{
                  Toolbar: GridToolbarExport,
                }}
                getRowId={(row) => row.id}
                className="tableDatagrid"
                autoHeight
              />
            </div>
          </div>
        </div>
      </div>

      <div className="row graph-controls">
        <div className="col">
          <label className="form-label">X-Axis:</label>
          <select
            value={xAxis}
            onChange={(e) => setXAxis(e.target.value)}
            className="form-select"
          >
            {options}
          </select>
        </div>

        <div className="col">
          <label className="form-label">Y-Axis:</label>
          <select
            value={yAxis}
            onChange={(e) => setYAxis(e.target.value)}
            className="form-select"
          >
            {options}
          </select>
        </div>

        <div className="col">
          <label className="form-label">Graph Type:</label>
          <select
            value={graphType}
            onChange={(e) => setGraphType(e.target.value)}
            className="form-select"
          >
            {graphTypes.map((type) => (
              <option key={type} value={type}>
                {type.charAt(0).toUpperCase() + type.slice(1)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {isGraphReady && (
        <div className="row align-items-center" id="graph-container">
          <div className="col align-items-center">
            <Plot data={graphData} layout={layout} />
          </div>
        </div>
      )}
    </div>
  );
};

export default GraphComponent;
