import React, { useState } from "react";
import NavbarComponent from "./Navbar";
import "./Landing_Page.css";
import overloadImage from "../../assets/overloadImage.jpg";
import largeUnstructured from "../../assets/largeUnstructured.jpg";
import assistant from "../../assets/assistant.svg";
import consultant from "../../assets/consultant.svg";
import analyst from "../../assets/analyst.svg"
import Footer from "./Footer";
import domainExpertsImage from "../../assets/domainExperts.svg";
import endAutomationImage from "../../assets/endAutomation.svg";
import genaiInitativesImage from "../../assets/genaiInitatives.svg";

function App() {
  const [activeCard, setActiveCard] = useState(1);
  const cardData = [
    {
      id: 1,
      title: "Domain Experts",
      content:
        "Team with experience of building Modern AI solutions across industries. dataeaze is making it easy to work with data for its client since last 8 years. Has built data platforms across cloud platforms (aws, gcp, azure, on prem), with large volume of data.",
      image: domainExpertsImage,
    },
    {
      id: 2,
      title: "End to End Automation",
      content:
        "Team who have helped multiple large corporates with end to end data automation. Has built modern data platforms across domains telecom, adtech, fintech, healthcare, edutech etc.",
      image: endAutomationImage,
    },
    {
      id: 3,
      title: "GenAI Initiatives Across Domains",
      content:
        "Team working on multiple GenAI initiatives across domains. Has built data platforms across cloud platforms (aws, gcp, azure, on prem), with large volume of data",
      image: genaiInitativesImage,
    },
  ];
  const handleCardClick = (cardId) => {
    setActiveCard(cardId === activeCard ? null : cardId);
  };
  const handleDemoButtonClick = () => {
    
    window.location.href = '/login';
  };

  return (
    <div className="app">
      <NavbarComponent />
      <section id="home" className="home-section">
        <h1 className="homeText">
          A GenAI assistant makes working with regulatory compliance easy.
          <button
            className="demo-buttonApp"
            onClick={() => handleDemoButtonClick()}
          >
            Get a Demo
          </button>
        </h1>
        <div className="col-12 cardProperty">
          <div className="col-4 cardView">
            <p className="lightText col-1">With bankereaze</p>
            <div className="cardDarktext col-3">
              Save time in search of regulatory compliance documents by 80%
            </div>
          </div>
          <div className="col-4 cardView">
            <p className="lightText col-1">With bankereaze</p>
            <div className="cardDarktext col-3">
              Get 360 degree summary of a given compliance document
            </div>
          </div>
          <div className="col-4 cardView">
            <p className="lightText col-1">With bankereaze</p>
            <div className="cardDarktext col-3">
              Access and analyse thousands of RBI and SEBI compliance circulars
            </div>
          </div>
        </div>
      </section>
      <section id="feature" className="feature-section">
        <h1 className="featureHead col-12">
          <span className="col-6">Working with Compliance</span>
          <span className="col-6 docflex">
            <span>Documents is</span>
            <span className="complexColor">Complex</span>
          </span>
        </h1>
        <div className="col-12 featureCard">
          <div
            className="col-6"
            style={{
              display: "flex",
              flexDirection: "row",
              justifyContent: "center",
            }}
          >
            <div
              className="col-3 lineH"
              style={{
                backgroundColor: "#F7FAFF",
                padding: "2%",
              }}
            >
              <span className="complexColor" style={{ fontSize: "30px" }}>
                Work overloaded
              </span>
              <h1 style={{ fontSize: "30px" }}>compliance officers</h1>
              <span
                style={{
                  inlineSize: "289px",
                  display: "flex",
                  lineHeight: "1",
                }}
              >
                Vast and ever-changing nature regulations have always been a
                risk for businesses.
              </span>
              <br />
              <span
                style={{
                  inlineSize: "185px",
                  display: "flex",
                  lineHeight: "1",
                }}
              >
                Compliance departments, consultants and experts are overloaded
                with information.
              </span>
            </div>
            <div className="col-3">
              <img
                src={overloadImage}
                alt="Logo"
                style={{
                  height: "304px",
                  width: "350px",
                }}
              />
            </div>
          </div>
          <div
            className="col-6"
            style={{
              display: "flex",
              flexDirection: "row",
              justifyContent: "center",
            }}
          >
            <div className="col-3">
              <img
                src={largeUnstructured}
                alt="Logo"
                style={{
                  height: "304px",
                  width: "350px",
                }}
              />
            </div>
            <div
              className="col-3"
              style={{
                backgroundColor: "#F7FAFF",
                padding: "2%",
              }}
            >
              <div style={{ inlineSize: "310px" }}>
                <span style={{ fontSize: "30px" }}>
                  Large unstructured document data,
                </span>
                <span className="complexColor" style={{ fontSize: "30px" }}>
                  hard to auto analyse
                </span>
              </div>
              <span
                style={{
                  inlineSize: "289px",
                  display: "flex",
                  lineHeight: "1",
                  marginTop: "3%",
                }}
              >
                With regulations the data is in the form of unstructured text,
                which made it a challenge for software systems to query and
                analyze.
              </span>
            </div>
          </div>
        </div>
        <div
          style={{
            textAlign: "center",
            fontSize: "40px",
            fontWeight: "600",
            fontFamily: "Zoho Puvi",
            marginTop: "6%",
          }}
        >
          <span className="complexColor" style={{ display: "block" }}>
            bankereaze is built to simplify
          </span>
          <span className="complexColor" style={{ display: "block" }}>
            compliance document analysis
          </span>
        </div>
        <div
          style={{
            display: "block",
            fontFamily: "Zoho Puvi",
            fontSize: "25px",
            textAlign: "center",
            marginTop: "2%",
            fontWeight: "bold",
          }}
        >
          <span style={{ display: "block" }}>
            With revolutionary advancements in GenAI,
          </span>
          <span style={{ display: "block" }}>Foundation Models and NLP</span>
        </div>
        <div className="col-12 singleCardContainer" style={{}}>
          <div className="cardWrapper">
            <div className="col-4">
              <img src={assistant} alt="Logo" />
              <h1>Assistant</h1>
              <span className="cardText">
                As a knowledge-assistant helps find information needed from a
                database of regulatory documents like acts, rules, regulations,
                master circulars, circular and notifications. The interface is
                chat based and the answers are supported by references.
              </span>
            </div>
            <div className="col-4">
              <img src={consultant} alt="Logo" />
              <h1>consultant</h1>
              <span className="cardText">
                The AI assists with, Alerts on impactful regulatory changes,
                Enlist the actions to be taken along with deadlines, Explain the
                regulatory change in the notification, Build a knowledge graph
                of the ever-changing rules to enable querying for applicability,
                impact, timelines of the rules
              </span>
            </div>
            <div className="col-4">
              <img src={analyst} alt="Logo" />
              <h1>Analyst</h1>
              <span className="cardText">
                Help analyze the numbers periodically published by regulatory
                bodies like NAVs, indexes etc in a natural language interface.
                The system can generate plots and human readable summaries in
                addition to tabular output.
              </span>
            </div>
          </div>
        </div>
        <div className="col-12 backgroundCurve">
          <div className="nextText">
            <span>Ready to take the next step?</span>
            <br />
            <span>Explore bankereaze now.</span>
            <br />
          </div>
          <button
            className="demo-buttonFeature"
            onClick={() => handleDemoButtonClick()}
          >
            Get Started
          </button>
        </div>
        <div
          style={{
            textAlign: "center",
            fontSize: "40px",
            fontWeight: "bold",
            fontFamily: "Zoho Puvi",
            marginTop: "4%",
          }}
        >
          <span>bankereaze is built by data experts</span>
          <br />
          <span>at dataeaze systems</span>
          <br />
        </div>
        <div class="col-12 contentWrapper">
          <div className="card-container col-9">
            {cardData.map((card) => (
              <div
                key={card.id}
                className={`feature-card ${
                  card.id === activeCard ? "active" : ""
                }`}
                onClick={() => handleCardClick(card.id)}
              >
                <div className="card-content col-3">
                  <h2>{card.title}</h2>
                  {card.id === activeCard && <p>{card.content}</p>}
                </div>
              </div>
            ))}
          </div>
          <div className="card-image col-3">
            {cardData.map((card) => (
              <div
                key={card.id}
                className={`feature-card-image ${
                  card.id === activeCard ? "active" : ""
                }`}
              >
                {card.id === activeCard && (
                  <img src={card.image} alt={card.title} />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>
      <section id="pricing" className="pricing-section">
        <div className="col-12 pricingBackgroundcurve">
          <div style={{ paddingTop: "100px" }}>
            <span>We have custom solution as per </span>
            <br />
            <span>your needs.</span>
            <br />
          </div>
        </div>
        <div className="pricing-cards">
          <div className="pricing-card basic">
            <h2>Basic</h2>
            <hr className="header-line"></hr>
            <div style={{ lineHeight: "1.4" }}>
              <span>Assistant</span>
              <br />
              <br />
              <br />
              <div className="hrLine-below"></div>
              <span>0.24 USD per 1K tokens</span>
              <br />
              <span style={{ textAlign: "center" }}>OR</span>
              <br />
              <span>0.00390 USD per request per </span>
              <br />
              <span>second</span>
            </div>
          </div>

          <div className="pricing-card premium">
            <h2>Premium</h2>
            <hr className="header-line"></hr>
            <div style={{ lineHeight: "1.4" }}>
              <span>Consultant</span>
              <br />
              <span>Analyst</span>
              <br />
              <span>Human</span>
              <br />
              <div className="hrLine-below"></div>
              <span>0.96 USD per 1K tokens</span>
              <br />
              <span>OR</span>
              <br />
              <span>0.01560 USD per request</span>
              <br />
              <span>per second</span>
            </div>
          </div>

          <div className="pricing-card enterprise">
            <h2>Enterprise</h2>
            <hr className="header-line"></hr>
            <div>
              <span>On-premise / virtual-private cloud</span>
              <br />
              <span>deployment</span>
              <br />
              <span>Bring your own data</span>
              <br />
              <span>Customisation to use cases</span>
              <div className="hrLine-below"></div>
              <span>Contact sales</span>
            </div>
          </div>
        </div>
      </section>
      <section id="contact" className="contact-section">
        <div
          style={{
            textAlign: "center",
            fontSize: "40px",
            fontWeight: "bold",
            fontFamily: "Zoho Puvi",
            marginTop: "4%",
          }}
        >
          <span>Get bankereaze demo</span>
          <br />
          <div
            style={{
              fontSize: "14px",
              fontFamily: "Zoho Puvi",
              fontWeight: "lighter",
            }}
          >
            <span>
              Fill out these details and we will get right back to you.
            </span>
            <br />
            <span>We are available 24/5, Monday - Friday</span>
          </div>
          <br />
        </div>

        <div className="contact-form">
          <form style={{ backgroundColor: "#f7faff" }}>
            <div className="form-input" style={{ width: "100%" }}>
              <input type="text" placeholder="Your Name*" required />
            </div>
            <div className="form-input" style={{ width: "calc(50% - 18px)" }}>
              <input type="text" placeholder="Contact Number*" required />
            </div>
            <div className="form-input">
              <input type="text" placeholder="Email ID*" required />
            </div>
            <div className="form-input" style={{ width: "calc(33% - 35px)" }}>
              <input type="text" placeholder="Company Name*" required />
            </div>
            <div className="form-input" style={{ width: "calc(33% - 30px)" }}>
              <input type="text" placeholder="Select Country" />
            </div>
            <div>
              <input type="text" placeholder="Looking For*" required />
            </div>

            <div className="form-input full-width">
              <textarea
                placeholder="Your Message"
                style={{ height: "100%" }}
              ></textarea>
            </div>
            <div className="submit-text">
              <input type="checkbox" id="agree" name="agree" required />
              By clicking submit you agree to our
              <span style={{ color: "#4FC2C9" }}>Privacy Policy.</span>
            </div>
            <button type="submit" className="submit-button">
              Contact Now
            </button>
          </form>
        </div>
      </section>
      <Footer />
    </div>
  );
}
function handleDemoButtonClick() {}

export default App;
