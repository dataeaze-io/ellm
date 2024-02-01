

import 'bootstrap/dist/css/bootstrap.min.css';
import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';

const GraphComponent = ({ data }) => {
  const [xAxis, setXAxis] = useState(Object.keys(data[0])[0]);
  const [yAxis, setYAxis] = useState(Object.keys(data[0])[Object.keys(data[0]).length - 1]);
  const [graphType, setGraphType] = useState('bar');

  const orderDates = data.map(item => item[xAxis]);
  const yAxisData = data.map(item => item[yAxis]);

  const graphData = [
    {
      x: orderDates,
      y: yAxisData,
      type: graphType,
      marker: {
        color: graphType === 'bar' ? 'blue' : 'red',
      },
    },
  ];

  const layout = {
    title: `Graph of ${xAxis} vs. ${yAxis}`,
    xaxis: {
      title: xAxis,
    },
    yaxis: {
      title: yAxis,
    },
  };

  const options = Object.keys(data[0]).map(key => (
    <option key={key} value={key}>
      {key}
    </option>
  ));

  const graphTypes = [
    'bar', 'line'
//    , 'scatter'
//    , 'box', 'histogram', 'pie',
//    'heatmap', 'contour', 'scatter3d', 'surface', 'mesh3d',
//    'scatterpolar', 'scattergeo', 'choropleth', 'scattermapbox',
//    'scattergl', 'parcoords', 'scatterternary', 'funnel', 'ohlc',
//    'candlestick', 'scatterpolargl', 'scattercarpet', 'contourcarpet',
    ,'histogram2d'
//    , 'histogram2dcontour'
//    , 'scattergl', 'scatter3d',
//    'scattergl', 'scattergl', 'scattergl', 'scattergl'
//     Add more graph types as needed
  ];

  const isGraphReady = xAxis && yAxis;

  // Show only the first 5 rows by default
  const defaultRowsToShow = 100;
  const initialRows = data.slice(0, defaultRowsToShow);

  return (
    <div className="container mt-4">
      <div className="row mt-4">
        <div className="col">
          <h3>Data Frame Table</h3>
          <div className="table-responsive" style={{ maxHeight: '400px', maxWidth: '800px' }}>
            <table className="table table-bordered table-striped">
              <thead className="thead-dark">
                <tr>
                  {Object.keys(data[0]).map(column => (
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
            </table>
          </div>
        </div>
      </div>

      <div className="row">
        <div className="col">
          <label className="form-label">X-Axis:</label>
          <select
            value={xAxis}
            onChange={e => setXAxis(e.target.value)}
            className="form-select"
          >
            {options}
          </select>
        </div>

        <div className="col">
          <label className="form-label">Y-Axis:</label>
          <select
            value={yAxis}
            onChange={e => setYAxis(e.target.value)}
            className="form-select"
          >
            {options}
          </select>
        </div>

        <div className="col">
          <label className="form-label">Graph Type:</label>
          <select
            value={graphType}
            onChange={e => setGraphType(e.target.value)}
            className="form-select"
          >
            {graphTypes.map(type => (
              <option key={type} value={type}>
                {type.charAt(0).toUpperCase() + type.slice(1)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {isGraphReady && (
        <div className="row mt-4">
          <div className="col">
            <Plot data={graphData} layout={layout} />
          </div>
        </div>
      )}
    </div>
  );
};

export default GraphComponent;


