import React, { useRef, useEffect } from 'react';
import { DataSet, Network } from 'vis-network/standalone';
import { ChatUI } from '../Chatapp/Chat';
import 'vis-network/styles/vis-network.css';
// const graphchatUIInstance = ChatUI();
const determineGroup = (doc) => {
    const label = doc.Nodelabel[0];

    if (label.toLowerCase().includes('circular')) {
      return 'group3';
    } else if (label.toLowerCase().includes('notification')) {
      return 'group3';
    } else if (label.toLowerCase().includes('act')) {
      return 'group2';
    } else if (label.toLowerCase().includes('direction')) {
      return 'group1';
    } else {
      return 'group0'
    }
  };
export const Graph = ({ jsonData, title, sendMessage }) => {
  const graphRef = useRef(null);
  const graphchatUIInstance = ChatUI();
  useEffect(() => {
    const menu = document.querySelector(".custom-menu");

    const transformData = (data) => {
      const nodes = [];
      const edges = [];
      if (data.circular && data.circular.length > 0) {
        nodes.push({
          id: data.circular[0].name,
          label: data.circular[0].name,
          title: `${data.circular[0].CurrSubject} - Date: ${data.circular[0].date}`,
          norm: data.circular[0].norm_name,
          date: data.circular[0].date,
          pdf_url: data.circular[0].path,
          group: 'group3',
          shape: 'dot',
          font: { color: 'black' },
          physics: false
        });
        let nodeid = 0;
        data.referredDocuments.forEach((doc) => {
          const groupId = determineGroup(doc);
          const uniqueId = `${doc.name}${nodeid++}`;
          nodes.push({
            id: uniqueId,
            docid: doc.name,
            label: doc.name,
            norm: doc.norm_name,
            date: doc.date,
            pdf_url: doc.path,
            title: `${doc.ReferredSubject} - Date: ${doc.date}`,
            shape: 'box',
            group: groupId,
            margin: 20,
            fixedsize: true,
          });

          edges.push({
            from: data.circular[0].name,
            to: uniqueId,
            label: data.relationship,
            title: data.relationship === 'refers to' ? doc.explanation : undefined
          });
        });
      }

      return { nodes: new DataSet(nodes), edges: new DataSet(edges) };
    };

    const { nodes, edges } = transformData(jsonData);
    const data = { nodes, edges };
    const options = {
      groups: {
        group1: { color: { background: '#ef898e', border: 'black' } },
        group2: { color: { background: '#80f5a0', border: 'black' } },
        group3: { color: { background: '#8ed8f3', border: 'black' } },
        group0: { color: { background: '#FFFFED', border: 'black' } }
      },
      nodes: {
        font: { color: 'black', face: 'Roboto' },
        size: 40,
        borderWidth: 2,
        shadow: true,
        shapeProperties: { useBorderWithImage: true }
      },
      edges: {
        width: 2,
        shadow: true,
        color: { color: '#848484', highlight: '#848484', hover: '#848484' },
        font: { face: 'Roboto' },
        arrows: { to: { enabled: true, scaleFactor: 1, type: 'arrow' } }
      },
      layout: {
        improvedLayout: true,
        hierarchical: { enabled: false }
      },
      physics: {
        barnesHut: {
          gravitationalConstant: -50000,
          centralGravity: 0,
          springLength: 200
        },
        maxVelocity: 10,
        minVelocity: 0,
        wind: { x: 0, y: 0 }
      },
      interaction: {
        hover: true,
        tooltipDelay: 200,
        hoverConnectedEdges: true
      }
    };

    const network = new Network(graphRef.current, data, options);
    network.stabilize();

    network.on("hoverEdge", (params) => {
      const edgeId = params.edge;
      const edgeData = network.body.edges[edgeId];
      network.canvas.body.container.style.cursor = edgeData.options.label === 'makes changes to' ? 'pointer' : 'default';
    });

    network.on("blurEdge", () => {
      network.canvas.body.container.style.cursor = 'default';
    });

    network.on("click", (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        const node = nodes.get(nodeId);
        graphchatUIInstance.handleNodeClick(node.pdf_url);
      } else if (params.edges.length > 0) {
        const edgeId = params.edges[0];
        const edge = network.body.edges[edgeId];
        if (edge.options.label === "makes changes to") {
          const startNode = network.body.data.nodes.get(edge.from);
          const endNode = network.body.data.nodes.get(edge.to);
          const data = {
            startNode: startNode.norm,
            startNodeDate: startNode.date,
            endNode: endNode.norm,
            endNodeDate: endNode.date
          };
          fetch('/explanation', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
          })
          .then(response => response.json())
          .then(data => {
            graphchatUIInstance.setModalData(data);
            graphchatUIInstance.setModalOpen(true);
          })
          .catch(error => console.error('Error:', error));
        }
      }
    });

    network.on("oncontext", (params) => {
      params.event.preventDefault();
      const nodeId = network.getNodeAt(params.pointer.DOM);
      if (nodeId) {
        const node = nodes.get(nodeId);
        graphchatUIInstance.handleCircularClick(params.event, node.norm, node.date);
        menu.style.display = 'block';
        menu.style.top = `${params.event.clientY}px`;
        menu.style.left = `${params.event.clientX}px`;
      }
    });

    document.getElementById('menu-option1').addEventListener('click', () => graphchatUIInstance.handleSendMessage('/references') && (menu.style.display = 'none'));
    document.getElementById('menu-option2').addEventListener('click', () => graphchatUIInstance.handleSendMessage('/changes') && (menu.style.display = 'none'));
    document.getElementById('menu-option4').addEventListener('click', () => graphchatUIInstance.handleSendMessage('/action') && (menu.style.display = 'none'));

    document.addEventListener('click', (event) => {
      if (!event.target.closest('.custom-menu')) {
        menu.style.display = 'none';
      }
    });

  }, [jsonData, sendMessage]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', height: '100%', width: '98%', overflow: 'hidden' }}>
      {title && <h2 style={{ marginBottom: '20px' }}>{title}</h2>}
      <div ref={graphRef} style={{ width: '100%', height: '600px', paddingBottom: '20px' }} />
      <div className="custom-menu" style={{ display: 'none', position: 'absolute', backgroundColor: '#ffffff', border: '1px solid #ddd', borderRadius: '5px', boxShadow: '0 0 5px rgba(0, 0, 0, 0.3)', zIndex: 1000 }}>
        <p id="menu-option1">/references</p>
        <p id="menu-option2">/changes</p>
        <p id="menu-option4">/action</p>
      </div>
      <div style={{ backgroundColor: '#ffffff', padding: '10px', paddingTop: '0px', borderRadius: '5px', boxShadow: '0 0 5px rgba(0, 0, 0, 0.3)', marginBottom: '20px', marginLeft: '20px' }}>
        <h3>Legend</h3>
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <LegendItem color="#8ed8f3" text="Circular" />
          <LegendItem color="#80f5a0" text="Act" />
          <LegendItem color="#ef898e" text="Master Direction" />
          <LegendItem color="#FFFFED" text="Other Notifications" />
        </div>
      </div>
    </div>
  );
};

const LegendItem = ({ color, text }) => (
  <div style={{ display: 'flex', alignItems: 'center', marginBottom: '5px' }}>
    <div style={{ width: '20px', height: '20px', backgroundColor: color, border: '1px solid black', marginRight: '5px' }}></div>
    <span>{text}</span>
  </div>
);

export default Graph;
