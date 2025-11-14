import React, { useState } from "react";
import "./MobileLanding_Page.css";
import domainExpertsImage from "../../assets/domainExperts.svg";
import endAutomationImage from "../../assets/endAutomation.svg";
import genaiInitativesImage from "../../assets/genaiInitatives.svg";
import NavbarComponent from "./Navbar";
import Footer from "./Footer";
import overloadImage from "../../assets/overloadImage.jpg";
import largeUnstructured from "../../assets/largeUnstructured.jpg";
import assistant from "../../assets/assistant.svg";
import consultant from "../../assets/consultant.svg";
import analyst from "../../assets/analyst.svg";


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

const MobileLandingPage = () => {
  const [activeCard, setActiveCard] = useState(1);
  const [showMore, setShowMore] = useState(false);

  // Features for enterprise
  const enterpriseFeatures = [
    "Works in customer tenant – private documents can be uploaded securely",
    "Choice of Models: Llama4, Phi4, GPT-4.1, DeepSeekV3",
    "Choice of Inference Providers: Azure AI Studio, Cerebras, Groq, SambaNova",
    "Audit Checklist and audit steps generations",
    "Document Comparator",
    "Q & A based on RAG on regulatory/internal documents",
    "Knowledge Graph for navigation",
    "Document Summaries",
    "Change summary between two documents",
    "Referencing document extraction",
    "Document Aggregator (RBI, SEBI, IRDAI, NPCI, etc.)",
    "Pre-populated database for seven Indian regulators",
    "Automated data pipeline for updated regulations",
    "Tool Selector Agentic Workflow",
    "API for integration with downstream apps",
    "Available on Azure Marketplace as Managed Application",
    "Conversational interface with text and voice input",
    "Role-based access control",
  ];

  const visibleFeatures = showMore
    ? enterpriseFeatures
    : enterpriseFeatures.slice(0, 5);
  const handleCardClick = (cardId) => {
    setActiveCard(cardId === activeCard ? null : cardId);
  };
  const scrollToSection = (sectionId) => {
    const element = document.getElementById(sectionId);
    if (element) {
      element.scrollIntoView({ behavior: "smooth" });
    }
  };
  const handleLinkClick = (sectionId) => {
    scrollToSection(sectionId);
  };
  const handleDemoButtonClick = () => {
    window.location.href = "/login";
  };
  return (
    <div className="mobile-landing-page">
      <NavbarComponent />
      <section id="home" className="home-sectionMob">
        <h1 className="homeTextMob">
          A GenAI assistant makes working with regulatory compliance easy.
        </h1>
        <button className="demo-buttonApp1" onClick={() => handleLinkClick("pricing")}>Get Complieaze</button>

        <div className="col-12 col-md-4  ">
          <div className="bg-small-container">
            <h4 className="home-section-heading">Accelerate Compliance Audits</h4>
            <p className="home-section-paragraph">
            Cut document review time from 200 hours to just 1 hour — for large (1000+) page regulations.
            </p>
          </div>
        </div>
        <div className="col-12 col-md-4 ">
          <div className="bg-small-container">
            <h4 className="home-section-heading">Stay Continuously Compliant</h4>
            <p className="home-section-paragraph">
            Stay ahead of every regulatory change with automated regulatory data pipeline.
            </p>
          </div>
        </div>
        <div className="col-12 col-md-4 ">
          <div className="bg-small-container">
            <h4 className="home-section-heading">Optimize Operations</h4>
            <p className="home-section-paragraph">
            Leverage Gen AI-driven tools built specifically to enhance accuracy and efficiency in audit and compliance workflows.
            </p>
          </div>
        </div>
      </section>

      <section id="feature" className="feature-section featureMob">
        <div className="bg-container-feature-section">
          <h1 className="feature-heading">
            Working with Compliance Documents is{" "}
            <span className="complex">Complex</span>
          </h1>
          <div className="bg-work-overload">
            <div>
              <img src={overloadImage} className="overloadImage" />
            </div>

            <h1 className="overload-heading">
              <span className="overload-span">Work overloaded</span> compliance
              officer
            </h1>
            <p className="overload-paragraph">
              Vast and ever-changing nature regulations have always been a risk
              for businesses. <br /> <br />
              Compliance departments, consultants and experts are overloaded
              with information.
            </p>
            <img src={largeUnstructured} className="largeUnstructured" />
            <h1 className="overload-heading">
              Laarge unstructured document data,
              <span className="overload-span"> hard to auto analyse</span>{" "}
            </h1>
            <p className="overload-paragraph">
              With regulations the data is in the form of unstructuredtext,
              which made it a challenge for software systems to query and
              analyze.
            </p>
          </div>

          <div>
            <h1 className="overload-bankereaze-heading">
              Complieaze is built to simplify compliance
            </h1>
            <h2 className="overload-bankereaze-paragraph">
              With revolutionary advancements in GenAl, Foundation Models and
              NLP
            </h2>
          </div>
          <div className="bg-whiteColor">
            <div>
              <img src={assistant} className="assistant" />
              <h4 className="ass-heading">Basic</h4>
              <ul className="cardText">
            <li>
              Audit Checklist generation powered by RegLLM (
              <a
                href="https://huggingface.co/dataeaze/RegLLM-v2-ChecklistPointsExtractor-Llama-3.2-3B"
                target="_blank"
                rel="noopener noreferrer"
              >
                fine tuned small language model
              </a>
              )
            </li>
            <li>Q &amp; A powered by Perplexity Sonar API</li>
            <li>Available on App Source Marketplace as SaaS</li>
          </ul>
            </div>
            <div>
              <img src={consultant} className="assistant" />
              <h4 className="ass-heading">Premium</h4>
              <ul className="cardText">
            <li>
              Audit Checklist generation powered by RegLLM (
              <a
                href="https://huggingface.co/dataeaze/RegLLM-v2-ChecklistPointsExtractor-Llama-3.2-3B"
                target="_blank"
                rel="noopener noreferrer"
              >
                fine tuned small language model
              </a>
              )
            </li>
            <li>Q &amp; A powered by Perplexity Sonar API</li>
            <li>Available on Azure Marketplace as SaaS</li>
            <li>As a rough estimate, 1 page ≈ 1000 tokens</li>
          </ul>
            </div>
            <div>
              <img src={analyst} className="assistant" />
              <h4 className="ass-heading">Enterprise</h4>
              <ul className="cardText">
            {visibleFeatures.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
          <button
            className="toggle-btn"
            onClick={() => setShowMore((prev) => !prev)}
          >
            {showMore ? "Show Less" : "Show More"}
          </button>
            </div>
          </div>
          <div className="col-12 backgroundCurveMob">
            <div className="nextTextMob">
              <span>Ready to take the next step?</span>
              <br />
              <span>Explore Complieaze now.</span>
              <br />
            </div>
            <button
              className="demo-buttonFeatureMob"
              onClick={() => handleDemoButtonClick()}
            >
              Get Started
            </button>
          </div>
          <div className="bg-domainExperts">
            <h1 className="domainExperts-heading">
               Complieaze is built by data <br />
              experts at dataeaze <br />
              systems
            </h1>
          </div>
          <div className="col-12 contentWrapperMob">
            <div className="card-containerMob col-9">
              {cardData.map((card) => (
                <div
                  key={card.id}
                  className={`feature-cardMob ${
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
            <div className="card-imageMob col-3">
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
        </div>
      </section>

      <section id="pricing" className="pricing-sectionMob">
  <div className="bg-priceSection">
    <h1 className="priceSection-heading">
      We have custom solution as per your needs.
    </h1>

    <div className="priceSectionCard1">
      <a
        href="https://appsource.microsoft.com/en-us/product/saas/dataeazesystemspvtltd1720620091242.complieaze-lite?tab=Overview"
        className="pricing-mobile-basic"
        target="_blank"
        rel="noopener noreferrer"
      >
        <img
          src="mircrosoft_appsource.webp"
          alt="Basic Plan"
          className="pricing-card-image"
        />
        <h2>Basic</h2>
        <h4 className="price-model">Complieaze-Lite-Appsource</h4>
        <hr className="header-line" />
        <div className="content-card">
          <p className="price-text">
            <strong>Pricing:</strong> $10 for 10 million tokens (fixed)
          </p>
          <div className="hrLine-below"></div>
        </div>
      </a>
    </div>

    <div className="priceSectionCard2">
      <a
        href="https://marketplace.microsoft.com/pt-pt/product/saas/dataeazesystemspvtltd1720620091242.complieaze_saas?tab=overview"
        className="pricing-mobile-premium"
        target="_blank"
        rel="noopener noreferrer"
      >
        <img
          src="microsoft_azure_marketplace.webp"
          alt="Premium Plan"
          className="pricing-card-image"
        />
        <h2>Premium</h2>
        <h4 className="price-model">Complieaze-Lite</h4>
        <hr className="header-line" />
        <div className="content-card">
          <p className="price-text"><strong>Pricing:</strong></p>
          <ul>
            <li>$10 per month for I</li>
            <li>$1 per 1 million tokens (pay-as-you-go)</li>
            <li>Special discounts for auditors & compliance officers</li>
          </ul>
          <div className="hrLine-below"></div>
        </div>
      </a>
    </div>

    <div className="priceSectionCard3">
      <a
        href="https://marketplace.microsoft.com/en-in/product/azure-applications/dataeazesystemspvtltd1720620091242.complieaze-id?tab=Overview"
        className="pricing-mobile-enterprise"
        target="_blank"
        rel="noopener noreferrer"
      >
        <img
          src="microsoft_azure_marketplace.webp"
          alt="Enterprise Plan"
          className="pricing-card-image"
        />
        <h2>Enterprise</h2>
        <h4 className="price-model">Complieaze</h4>
        <hr className="header-line" />
        <div className="content">
          <p className="price-text">
            <strong>Pricing:</strong> $1000/month + Azure infrastructure costs
          </p>
          <div className="hrLine-below"></div>
        </div>
      </a>
    </div>
  </div>
</section>

      <section id="contact" className="contact-sectionMob">
        <div className="bg-form">
          <h1 className="get-banker-heading">Get Complieaze demo</h1>
          <p className="get-banker-paragraph">
            Fill out these details and we will get right back to you. <br />
            We are available 24/5, Monday - Friday
          </p>

          <div className="container">
            <form id="myForm">
              <div>
                <input
                  type="text"
                  className="form-control"
                  placeholder="   Your Name*"
                />
              </div>
              <div>
                <input
                  type="text"
                  className="form-control"
                  placeholder="   Contact Number*"
                />
              </div>
              <div>
                <input
                  type="text"
                  className="form-control"
                  placeholder="   Email ID*"
                />
              </div>
              <div>
                <input
                  type="text"
                  className="form-control"
                  placeholder="   Company Name*"
                />
              </div>
              <div>
                <select className="form-control-looking">
                  <option value="India">Select Country</option>
                  <option value="None">None</option>
                  <option value="India">India</option>
                  <option value="America">America</option>
                  <option value="Australia">Australia</option>
                  <option value="Bangladesh">Bangladesh</option>
                </select>
              </div>
              <div>
                <select className="form-control-looking">
                  <option value="Looking For">Looking for*</option>
                  <option value="India">India</option>
                  <option value="America">America</option>
                  <option value="Australia">Australia</option>
                  <option value="Bangladesh">Bangladesh</option>
                </select>
              </div>
              <div>
                <input
                  type="textarea"
                  className="form-control1"
                  placeholder="   Your Message"
                />
              </div>
              <div style={{ display: "flex" }}>
                <input type="checkbox" className="from-control mobBox" />
                <span className="textPolicyMob">
                  By clicking submit you agree to our{" "}
                  <span className="clicking">Privacy Policy</span>
                </span>
              </div>
              <button className="button">Contact Now</button>
            </form>
          </div>
          <div></div>
        </div>
      </section>
      <Footer />
    </div>
  );
};

export default MobileLandingPage;
