--
-- PostgreSQL database dump
--

-- Dumped from database version 16.8 (Ubuntu 16.8-1.pgdg20.04+1)
-- Dumped by pg_dump version 17.4 (Ubuntu 17.4-1.pgdg20.04+2)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: acl_rule; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.acl_rule (
    acl_id integer NOT NULL,
    username character varying(255),
    role character varying(255)[],
    regulator character varying(255)[],
    lob text
);


ALTER TABLE public.acl_rule OWNER TO postgres;

--
-- Name: acl_rule_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.acl_rule_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.acl_rule_id_seq OWNER TO postgres;

--
-- Name: acl_rule_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.acl_rule_id_seq OWNED BY public.acl_rule.acl_id;


--
-- Name: audit_llm_metering; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.audit_llm_metering (
    audit_token_usage_id integer NOT NULL,
    user_id text,
    date date,
    input_tokens integer,
    output_tokens integer,
    questions_count integer,
    vector_db_access character varying,
    creation_ts timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    update_ts timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


ALTER TABLE public.audit_llm_metering OWNER TO postgres;

--
-- Name: audit_llm_metering2; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.audit_llm_metering2 (
    audit_token_usage_id integer NOT NULL,
    user_id text,
    date timestamp without time zone,
    input_tokens integer,
    output_tokens integer,
    questions_count integer,
    vector_db_access character varying
);


ALTER TABLE public.audit_llm_metering2 OWNER TO postgres;

--
-- Name: audit_llm_metering2_audit_token_usage_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.audit_llm_metering2_audit_token_usage_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_llm_metering2_audit_token_usage_id_seq OWNER TO postgres;

--
-- Name: audit_llm_metering2_audit_token_usage_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.audit_llm_metering2_audit_token_usage_id_seq OWNED BY public.audit_llm_metering2.audit_token_usage_id;


--
-- Name: audit_llm_metering_audit_token_usage_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.audit_llm_metering_audit_token_usage_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_llm_metering_audit_token_usage_id_seq OWNER TO postgres;

--
-- Name: audit_llm_metering_audit_token_usage_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.audit_llm_metering_audit_token_usage_id_seq OWNED BY public.audit_llm_metering.audit_token_usage_id;


--
-- Name: cfg_plan_details; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.cfg_plan_details (
    plan_id integer NOT NULL,
    limiting_kpi character varying NOT NULL,
    limit_kpi_value integer
);


ALTER TABLE public.cfg_plan_details OWNER TO postgres;

--
-- Name: cfg_plans_master; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.cfg_plans_master (
    plan_id integer NOT NULL,
    plan_name character varying
);


ALTER TABLE public.cfg_plans_master OWNER TO postgres;

--
-- Name: cfg_plans_master_plan_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.cfg_plans_master_plan_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cfg_plans_master_plan_id_seq OWNER TO postgres;

--
-- Name: cfg_plans_master_plan_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.cfg_plans_master_plan_id_seq OWNED BY public.cfg_plans_master.plan_id;


--
-- Name: cfg_user_plan_mapping; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.cfg_user_plan_mapping (
    user_id text NOT NULL,
    plan_id integer
);


ALTER TABLE public.cfg_user_plan_mapping OWNER TO postgres;

--
-- Name: cfg_users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.cfg_users (
    user_id integer NOT NULL,
    user_name character varying NOT NULL,
    firstname character varying NOT NULL,
    lastname character varying NOT NULL,
    invitation_status character varying,
    creation_ts timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    lob text
);


ALTER TABLE public.cfg_users OWNER TO postgres;

--
-- Name: cfg_users_user_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.cfg_users_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.cfg_users_user_id_seq OWNER TO postgres;

--
-- Name: cfg_users_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.cfg_users_user_id_seq OWNED BY public.cfg_users.user_id;


--
-- Name: chat_history; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.chat_history (
    chat_id integer NOT NULL,
    username character varying,
    chatname character varying,
    message jsonb,
    creation_date timestamp with time zone,
    update_date timestamp with time zone,
    mode text,
    qa_context text,
    doc_id text
);


ALTER TABLE public.chat_history OWNER TO postgres;

--
-- Name: chat_history_chat_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.chat_history_chat_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.chat_history_chat_id_seq OWNER TO postgres;

--
-- Name: chat_history_chat_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.chat_history_chat_id_seq OWNED BY public.chat_history.chat_id;


--
-- Name: chat_master; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.chat_master (
    chat_id integer NOT NULL,
    username character varying,
    chatname character varying,
    message jsonb,
    creation_date timestamp with time zone,
    update_date timestamp with time zone
);


ALTER TABLE public.chat_master OWNER TO postgres;

--
-- Name: chat_master_chat_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.chat_master_chat_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.chat_master_chat_id_seq OWNER TO postgres;

--
-- Name: chat_master_chat_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.chat_master_chat_id_seq OWNED BY public.chat_master.chat_id;


--
-- Name: chat_question_master; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.chat_question_master (
    question_id integer NOT NULL,
    chat_id integer,
    question text,
    answer text,
    is_answer_returned boolean,
    user_feedback_incorrect_flag boolean,
    user_feedback_irrelevant_flag boolean,
    creation_date timestamp with time zone,
    update_date timestamp with time zone
);


ALTER TABLE public.chat_question_master OWNER TO postgres;

--
-- Name: chat_question_master_question_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.chat_question_master_question_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.chat_question_master_question_id_seq OWNER TO postgres;

--
-- Name: chat_question_master_question_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.chat_question_master_question_id_seq OWNED BY public.chat_question_master.question_id;


--
-- Name: chat_table; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.chat_table (
    id integer NOT NULL,
    username character varying,
    message jsonb,
    chatname character varying,
    query_question text,
    is_answer_returned boolean,
    answer_returned text,
    user_feedback_incorrect_flag boolean,
    user_feedback_irrelevant boolean,
    creation_ts timestamp with time zone,
    last_update_ts timestamp with time zone
);


ALTER TABLE public.chat_table OWNER TO postgres;

--
-- Name: chat_table_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.chat_table_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.chat_table_id_seq OWNER TO postgres;

--
-- Name: chat_table_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.chat_table_id_seq OWNED BY public.chat_table.id;


--
-- Name: checklist_dislike_feedback; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.checklist_dislike_feedback (
    id integer NOT NULL,
    doc_id text NOT NULL,
    username text,
    question text,
    section text,
    recommended_checklist_point text,
    recommended_audit_steps text,
    feedback text NOT NULL,
    feedback_category text,
    correct_response text,
    feedback_details text,
    rating integer,
    creation_date timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    audit_steps_id character varying(255),
    checklist_id character varying(255)
);


ALTER TABLE public.checklist_dislike_feedback OWNER TO postgres;

--
-- Name: checklist_dislike_feedback_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.checklist_dislike_feedback_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.checklist_dislike_feedback_id_seq OWNER TO postgres;

--
-- Name: checklist_dislike_feedback_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.checklist_dislike_feedback_id_seq OWNED BY public.checklist_dislike_feedback.id;


--
-- Name: checklist_like_feedback; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.checklist_like_feedback (
    id integer NOT NULL,
    doc_id text NOT NULL,
    username text,
    question text,
    section text,
    recommended_checklist_point text,
    recommended_audit_steps text,
    feedback text NOT NULL,
    feedback_details text,
    creation_date timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    audit_steps_id character varying(255),
    checklist_id character varying(255)
);


ALTER TABLE public.checklist_like_feedback OWNER TO postgres;

--
-- Name: checklist_like_feedback_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.checklist_like_feedback_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.checklist_like_feedback_id_seq OWNER TO postgres;

--
-- Name: checklist_like_feedback_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.checklist_like_feedback_id_seq OWNED BY public.checklist_like_feedback.id;


--
-- Name: dislike_feedback; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.dislike_feedback (
    id integer NOT NULL,
    username text,
    question text,
    answer json,
    is_answer_returned boolean,
    feedback text NOT NULL,
    feedback_category text,
    feedback_details text,
    rating integer,
    creation_date timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    correct_response text
);


ALTER TABLE public.dislike_feedback OWNER TO postgres;

--
-- Name: dislike_feedback_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.dislike_feedback_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.dislike_feedback_id_seq OWNER TO postgres;

--
-- Name: dislike_feedback_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.dislike_feedback_id_seq OWNED BY public.dislike_feedback.id;


--
-- Name: like_feedback; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.like_feedback (
    id integer NOT NULL,
    username text,
    question text,
    answer json,
    is_answer_returned boolean,
    feedback text NOT NULL,
    feedback_details text,
    creation_date timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


ALTER TABLE public.like_feedback OWNER TO postgres;

--
-- Name: like_feedback_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.like_feedback_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.like_feedback_id_seq OWNER TO postgres;

--
-- Name: like_feedback_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.like_feedback_id_seq OWNED BY public.like_feedback.id;


--
-- Name: rbac_admins; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.rbac_admins (
    admin_id integer NOT NULL,
    admin_username character varying(255) NOT NULL
);


ALTER TABLE public.rbac_admins OWNER TO postgres;

--
-- Name: rbac_admins_admin_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.rbac_admins_admin_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.rbac_admins_admin_id_seq OWNER TO postgres;

--
-- Name: rbac_admins_admin_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.rbac_admins_admin_id_seq OWNED BY public.rbac_admins.admin_id;


--
-- Name: regulators; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.regulators (
    regulator_id integer NOT NULL,
    regulator character varying(255) NOT NULL,
    description text,
    lob character varying(255)
);


ALTER TABLE public.regulators OWNER TO postgres;

--
-- Name: regulators_regulator_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.regulators_regulator_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.regulators_regulator_id_seq OWNER TO postgres;

--
-- Name: regulators_regulator_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.regulators_regulator_id_seq OWNED BY public.regulators.regulator_id;


--
-- Name: token_limit_config; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.token_limit_config (
    id integer NOT NULL,
    token_limit integer DEFAULT 0 NOT NULL,
    max_token_value integer DEFAULT 10000 NOT NULL
);


ALTER TABLE public.token_limit_config OWNER TO postgres;

--
-- Name: token_limit_config_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.token_limit_config_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.token_limit_config_id_seq OWNER TO postgres;

--
-- Name: token_limit_config_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.token_limit_config_id_seq OWNED BY public.token_limit_config.id;


--
-- Name: unique_users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.unique_users (
    user_id integer NOT NULL,
    login_type text,
    login_username text,
    first_login_date_ts timestamp without time zone DEFAULT now(),
    creation_ts timestamp without time zone DEFAULT now(),
    update_ts timestamp without time zone DEFAULT now()
);


ALTER TABLE public.unique_users OWNER TO postgres;

--
-- Name: unique_users_user_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.unique_users_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.unique_users_user_id_seq OWNER TO postgres;

--
-- Name: unique_users_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.unique_users_user_id_seq OWNED BY public.unique_users.user_id;


--
-- Name: user_actions_audit; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.user_actions_audit (
    audit_record_id integer NOT NULL,
    user_id text,
    action character varying,
    action_ts timestamp without time zone,
    action_status character varying,
    action_error character varying,
    action_details character varying,
    creation_ts timestamp without time zone DEFAULT now(),
    update_ts timestamp without time zone
);


ALTER TABLE public.user_actions_audit OWNER TO postgres;

--
-- Name: user_actions_audit_audit_record_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.user_actions_audit_audit_record_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_actions_audit_audit_record_id_seq OWNER TO postgres;

--
-- Name: user_actions_audit_audit_record_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.user_actions_audit_audit_record_id_seq OWNED BY public.user_actions_audit.audit_record_id;


--
-- Name: user_audit; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.user_audit (
    id integer NOT NULL,
    username character varying(255) NOT NULL,
    regulator character varying(255) NOT NULL,
    command character varying(255) NOT NULL,
    "timestamp" timestamp with time zone DEFAULT now(),
    parameter jsonb
);


ALTER TABLE public.user_audit OWNER TO postgres;

--
-- Name: user_audit_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.user_audit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_audit_id_seq OWNER TO postgres;

--
-- Name: user_audit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.user_audit_id_seq OWNED BY public.user_audit.id;


--
-- Name: user_invitations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.user_invitations (
    invitation_id integer NOT NULL,
    invitee_email character varying(255) NOT NULL,
    created_at timestamp without time zone NOT NULL,
    inviter_email character varying(255),
    lob text
);


ALTER TABLE public.user_invitations OWNER TO postgres;

--
-- Name: user_invitations_invitation_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.user_invitations_invitation_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_invitations_invitation_id_seq OWNER TO postgres;

--
-- Name: user_invitations_invitation_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.user_invitations_invitation_id_seq OWNED BY public.user_invitations.invitation_id;


--
-- Name: user_roles; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.user_roles (
    role character varying(255),
    description text,
    operations character varying(255)[],
    role_id integer NOT NULL,
    permission text[]
);


ALTER TABLE public.user_roles OWNER TO postgres;

--
-- Name: user_roles_role_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.user_roles_role_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_roles_role_id_seq OWNER TO postgres;

--
-- Name: user_roles_role_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.user_roles_role_id_seq OWNED BY public.user_roles.role_id;


--
-- Name: acl_rule acl_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.acl_rule ALTER COLUMN acl_id SET DEFAULT nextval('public.acl_rule_id_seq'::regclass);


--
-- Name: audit_llm_metering audit_token_usage_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_llm_metering ALTER COLUMN audit_token_usage_id SET DEFAULT nextval('public.audit_llm_metering_audit_token_usage_id_seq'::regclass);


--
-- Name: audit_llm_metering2 audit_token_usage_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_llm_metering2 ALTER COLUMN audit_token_usage_id SET DEFAULT nextval('public.audit_llm_metering2_audit_token_usage_id_seq'::regclass);


--
-- Name: cfg_plans_master plan_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_plans_master ALTER COLUMN plan_id SET DEFAULT nextval('public.cfg_plans_master_plan_id_seq'::regclass);


--
-- Name: cfg_users user_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_users ALTER COLUMN user_id SET DEFAULT nextval('public.cfg_users_user_id_seq'::regclass);


--
-- Name: chat_history chat_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_history ALTER COLUMN chat_id SET DEFAULT nextval('public.chat_history_chat_id_seq'::regclass);


--
-- Name: chat_master chat_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_master ALTER COLUMN chat_id SET DEFAULT nextval('public.chat_master_chat_id_seq'::regclass);


--
-- Name: chat_question_master question_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_question_master ALTER COLUMN question_id SET DEFAULT nextval('public.chat_question_master_question_id_seq'::regclass);


--
-- Name: chat_table id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_table ALTER COLUMN id SET DEFAULT nextval('public.chat_table_id_seq'::regclass);


--
-- Name: checklist_dislike_feedback id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.checklist_dislike_feedback ALTER COLUMN id SET DEFAULT nextval('public.checklist_dislike_feedback_id_seq'::regclass);


--
-- Name: checklist_like_feedback id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.checklist_like_feedback ALTER COLUMN id SET DEFAULT nextval('public.checklist_like_feedback_id_seq'::regclass);


--
-- Name: dislike_feedback id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.dislike_feedback ALTER COLUMN id SET DEFAULT nextval('public.dislike_feedback_id_seq'::regclass);


--
-- Name: like_feedback id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.like_feedback ALTER COLUMN id SET DEFAULT nextval('public.like_feedback_id_seq'::regclass);


--
-- Name: rbac_admins admin_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.rbac_admins ALTER COLUMN admin_id SET DEFAULT nextval('public.rbac_admins_admin_id_seq'::regclass);


--
-- Name: regulators regulator_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.regulators ALTER COLUMN regulator_id SET DEFAULT nextval('public.regulators_regulator_id_seq'::regclass);


--
-- Name: token_limit_config id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_limit_config ALTER COLUMN id SET DEFAULT nextval('public.token_limit_config_id_seq'::regclass);


--
-- Name: unique_users user_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.unique_users ALTER COLUMN user_id SET DEFAULT nextval('public.unique_users_user_id_seq'::regclass);


--
-- Name: user_actions_audit audit_record_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_actions_audit ALTER COLUMN audit_record_id SET DEFAULT nextval('public.user_actions_audit_audit_record_id_seq'::regclass);


--
-- Name: user_audit id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_audit ALTER COLUMN id SET DEFAULT nextval('public.user_audit_id_seq'::regclass);


--
-- Name: user_invitations invitation_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_invitations ALTER COLUMN invitation_id SET DEFAULT nextval('public.user_invitations_invitation_id_seq'::regclass);


--
-- Name: user_roles role_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_roles ALTER COLUMN role_id SET DEFAULT nextval('public.user_roles_role_id_seq'::regclass);


--
-- Data for Name: acl_rule; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.acl_rule (acl_id, username, role, regulator, lob) FROM stdin;
\.


--
-- Data for Name: audit_llm_metering; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.audit_llm_metering (audit_token_usage_id, user_id, date, input_tokens, output_tokens, questions_count, vector_db_access, creation_ts, update_ts) FROM stdin;
\.


--
-- Data for Name: audit_llm_metering2; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.audit_llm_metering2 (audit_token_usage_id, user_id, date, input_tokens, output_tokens, questions_count, vector_db_access) FROM stdin;
\.


--
-- Data for Name: cfg_plan_details; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.cfg_plan_details (plan_id, limiting_kpi, limit_kpi_value) FROM stdin;
1	questions_count	20
2	questions_count	100
3	questions_count	500
\.


--
-- Data for Name: cfg_plans_master; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.cfg_plans_master (plan_id, plan_name) FROM stdin;
1	Basic Plan
2	Premium Plan
3	Enterprise Plan
\.


--
-- Data for Name: cfg_user_plan_mapping; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.cfg_user_plan_mapping (user_id, plan_id) FROM stdin;
vaishnavi.avhad@dataeaze.io	1
\.


--
-- Data for Name: cfg_users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.cfg_users (user_id, user_name, firstname, lastname, invitation_status, creation_ts, lob) FROM stdin;
\.


--
-- Data for Name: chat_history; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.chat_history (chat_id, username, chatname, message, creation_date, update_date, mode, qa_context, doc_id) FROM stdin;
\.


--
-- Data for Name: chat_master; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.chat_master (chat_id, username, chatname, message, creation_date, update_date) FROM stdin;
\.


--
-- Data for Name: chat_question_master; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.chat_question_master (question_id, chat_id, question, answer, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag, creation_date, update_date) FROM stdin;
\.


--
-- Data for Name: chat_table; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.chat_table (id, username, message, chatname, query_question, is_answer_returned, answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant, creation_ts, last_update_ts) FROM stdin;
\.


--
-- Data for Name: checklist_dislike_feedback; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.checklist_dislike_feedback (id, doc_id, username, question, section, recommended_checklist_point, recommended_audit_steps, feedback, feedback_category, correct_response, feedback_details, rating, creation_date, audit_steps_id, checklist_id) FROM stdin;
\.


--
-- Data for Name: checklist_like_feedback; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.checklist_like_feedback (id, doc_id, username, question, section, recommended_checklist_point, recommended_audit_steps, feedback, feedback_details, creation_date, audit_steps_id, checklist_id) FROM stdin;
\.


--
-- Data for Name: dislike_feedback; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.dislike_feedback (id, username, question, answer, is_answer_returned, feedback, feedback_category, feedback_details, rating, creation_date, correct_response) FROM stdin;
\.


--
-- Data for Name: like_feedback; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.like_feedback (id, username, question, answer, is_answer_returned, feedback, feedback_details, creation_date) FROM stdin;
\.


--
-- Data for Name: rbac_admins; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.rbac_admins (admin_id, admin_username) FROM stdin;
\.


--
-- Data for Name: regulators; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.regulators (regulator_id, regulator, description, lob) FROM stdin;
42	Test	abc	ABFL,ABSLI,ABHFL,ABSAMC,ABCL,ABFSSL,ABHI,ABML,ABCD
13	SEBI	The regulator that releases SEBI circulars, notifications, and regulations for India's securities markets.	Securities markets, stock exchanges, corporate governance
14	RBI	The regulator that issues RBI guidelines, circulars, and policy updates for banks and financial institutions in India.	Securities markets, stock exchanges, corporate governance.
58	NPCI	abc	ABFL,ABSLI,ABHFL,ABSAMC,ABCL,ABFSSL,ABHI,ABML,ABCD
\.


--
-- Data for Name: token_limit_config; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.token_limit_config (id, token_limit, max_token_value) FROM stdin;
1	555	10000
\.


--
-- Data for Name: unique_users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.unique_users (user_id, login_type, login_username, first_login_date_ts, creation_ts, update_ts) FROM stdin;
\.


--
-- Data for Name: user_actions_audit; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.user_actions_audit (audit_record_id, user_id, action, action_ts, action_status, action_error, action_details, creation_ts, update_ts) FROM stdin;
\.


--
-- Data for Name: user_audit; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.user_audit (id, username, regulator, command, "timestamp", parameter) FROM stdin;
\.


--
-- Data for Name: user_invitations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.user_invitations (invitation_id, invitee_email, created_at, inviter_email, lob) FROM stdin;
\.


--
-- Data for Name: user_roles; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.user_roles (role, description, operations, role_id, permission) FROM stdin;
Regulator Reader	Read access to regulatory documents and information	{action,changes,circular,circularqa,compliance,question,references,browse_document}	30	{read}
Super Admin	Full  access to regulatory documents and information	{"Full Access"}	29	{read}
Regulator Admin	Read and upload  access to regulatory documents and information	{action,changes,compliance,references,question,circularqa,upload_docs,circular,browse_document}	17	{read,write}
Billing Admin	To change the exceed token limit	{billing_admin}	38	{read}
\.


--
-- Name: acl_rule_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.acl_rule_id_seq', 198, true);


--
-- Name: audit_llm_metering2_audit_token_usage_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.audit_llm_metering2_audit_token_usage_id_seq', 252, true);


--
-- Name: audit_llm_metering_audit_token_usage_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.audit_llm_metering_audit_token_usage_id_seq', 61, true);


--
-- Name: cfg_plans_master_plan_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.cfg_plans_master_plan_id_seq', 1, false);


--
-- Name: cfg_users_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.cfg_users_user_id_seq', 148, true);


--
-- Name: chat_history_chat_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.chat_history_chat_id_seq', 759, true);


--
-- Name: chat_master_chat_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.chat_master_chat_id_seq', 147, true);


--
-- Name: chat_question_master_question_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.chat_question_master_question_id_seq', 227, true);


--
-- Name: chat_table_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.chat_table_id_seq', 363, true);


--
-- Name: checklist_dislike_feedback_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.checklist_dislike_feedback_id_seq', 89, true);


--
-- Name: checklist_like_feedback_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.checklist_like_feedback_id_seq', 51, true);


--
-- Name: dislike_feedback_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.dislike_feedback_id_seq', 22, true);


--
-- Name: like_feedback_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.like_feedback_id_seq', 27, true);


--
-- Name: rbac_admins_admin_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.rbac_admins_admin_id_seq', 2, true);


--
-- Name: regulators_regulator_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.regulators_regulator_id_seq', 62, true);


--
-- Name: token_limit_config_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.token_limit_config_id_seq', 1, true);


--
-- Name: unique_users_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.unique_users_user_id_seq', 37, true);


--
-- Name: user_actions_audit_audit_record_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.user_actions_audit_audit_record_id_seq', 3341, true);


--
-- Name: user_audit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.user_audit_id_seq', 8149, true);


--
-- Name: user_invitations_invitation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.user_invitations_invitation_id_seq', 153, true);


--
-- Name: user_roles_role_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.user_roles_role_id_seq', 35, true);


--
-- Name: acl_rule acl_rule_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.acl_rule
    ADD CONSTRAINT acl_rule_pkey PRIMARY KEY (acl_id);


--
-- Name: audit_llm_metering2 audit_llm_metering2_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_llm_metering2
    ADD CONSTRAINT audit_llm_metering2_pkey PRIMARY KEY (audit_token_usage_id);


--
-- Name: audit_llm_metering audit_llm_metering_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_llm_metering
    ADD CONSTRAINT audit_llm_metering_pkey PRIMARY KEY (audit_token_usage_id);


--
-- Name: audit_llm_metering audit_llm_metering_user_id_date_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_llm_metering
    ADD CONSTRAINT audit_llm_metering_user_id_date_key UNIQUE (user_id, date);


--
-- Name: cfg_plan_details cfg_plan_details_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_plan_details
    ADD CONSTRAINT cfg_plan_details_pkey PRIMARY KEY (plan_id, limiting_kpi);


--
-- Name: cfg_plans_master cfg_plans_master_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_plans_master
    ADD CONSTRAINT cfg_plans_master_pkey PRIMARY KEY (plan_id);


--
-- Name: cfg_user_plan_mapping cfg_user_plan_mapping_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_user_plan_mapping
    ADD CONSTRAINT cfg_user_plan_mapping_pkey PRIMARY KEY (user_id);


--
-- Name: cfg_users cfg_users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_users
    ADD CONSTRAINT cfg_users_pkey PRIMARY KEY (user_id);


--
-- Name: cfg_users cfg_users_user_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_users
    ADD CONSTRAINT cfg_users_user_name_key UNIQUE (user_name);


--
-- Name: chat_history chat_history_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_history
    ADD CONSTRAINT chat_history_pkey PRIMARY KEY (chat_id);


--
-- Name: chat_master chat_master_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_master
    ADD CONSTRAINT chat_master_pkey PRIMARY KEY (chat_id);


--
-- Name: chat_question_master chat_question_master_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_question_master
    ADD CONSTRAINT chat_question_master_pkey PRIMARY KEY (question_id);


--
-- Name: chat_table chat_table_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_table
    ADD CONSTRAINT chat_table_pkey PRIMARY KEY (id);


--
-- Name: checklist_dislike_feedback checklist_dislike_feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.checklist_dislike_feedback
    ADD CONSTRAINT checklist_dislike_feedback_pkey PRIMARY KEY (id);


--
-- Name: checklist_like_feedback checklist_like_feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.checklist_like_feedback
    ADD CONSTRAINT checklist_like_feedback_pkey PRIMARY KEY (id);


--
-- Name: dislike_feedback dislike_feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.dislike_feedback
    ADD CONSTRAINT dislike_feedback_pkey PRIMARY KEY (id);


--
-- Name: like_feedback like_feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.like_feedback
    ADD CONSTRAINT like_feedback_pkey PRIMARY KEY (id);


--
-- Name: rbac_admins rbac_admins_admin_username_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.rbac_admins
    ADD CONSTRAINT rbac_admins_admin_username_key UNIQUE (admin_username);


--
-- Name: rbac_admins rbac_admins_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.rbac_admins
    ADD CONSTRAINT rbac_admins_pkey PRIMARY KEY (admin_id);


--
-- Name: regulators regulators_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.regulators
    ADD CONSTRAINT regulators_pkey PRIMARY KEY (regulator_id);


--
-- Name: token_limit_config token_limit_config_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_limit_config
    ADD CONSTRAINT token_limit_config_pkey PRIMARY KEY (id);


--
-- Name: unique_users unique_users_login_username_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.unique_users
    ADD CONSTRAINT unique_users_login_username_key UNIQUE (login_username);


--
-- Name: unique_users unique_users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.unique_users
    ADD CONSTRAINT unique_users_pkey PRIMARY KEY (user_id);


--
-- Name: user_actions_audit user_actions_audit_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_actions_audit
    ADD CONSTRAINT user_actions_audit_pkey PRIMARY KEY (audit_record_id);


--
-- Name: user_audit user_audit_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_audit
    ADD CONSTRAINT user_audit_pkey PRIMARY KEY (id);


--
-- Name: user_invitations user_invitations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_invitations
    ADD CONSTRAINT user_invitations_pkey PRIMARY KEY (invitation_id);


--
-- Name: user_roles user_roles_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT user_roles_pkey PRIMARY KEY (role_id);


--
-- Name: idx_chat_table_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_chat_table_username ON public.chat_table USING btree (username);


--
-- Name: ix_cfg_plans_master_plan_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cfg_plans_master_plan_id ON public.cfg_plans_master USING btree (plan_id);


--
-- Name: ix_cfg_plans_master_plan_name; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cfg_plans_master_plan_name ON public.cfg_plans_master USING btree (plan_name);


--
-- Name: ix_cfg_user_plan_mapping_user_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_cfg_user_plan_mapping_user_id ON public.cfg_user_plan_mapping USING btree (user_id);


--
-- Name: cfg_plan_details cfg_plan_details_plan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_plan_details
    ADD CONSTRAINT cfg_plan_details_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.cfg_plans_master(plan_id);


--
-- Name: cfg_user_plan_mapping cfg_user_plan_mapping_plan_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cfg_user_plan_mapping
    ADD CONSTRAINT cfg_user_plan_mapping_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.cfg_plans_master(plan_id);


--
-- Name: chat_question_master chat_question_master_chat_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.chat_question_master
    ADD CONSTRAINT chat_question_master_chat_id_fkey FOREIGN KEY (chat_id) REFERENCES public.chat_master(chat_id);


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

REVOKE USAGE ON SCHEMA public FROM PUBLIC;
GRANT ALL ON SCHEMA public TO PUBLIC;


--
-- Name: FUNCTION pg_replication_origin_advance(text, pg_lsn); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_advance(text, pg_lsn) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_create(text); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_create(text) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_drop(text); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_drop(text) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_oid(text); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_oid(text) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_progress(text, boolean); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_progress(text, boolean) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_session_is_setup(); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_session_is_setup() TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_session_progress(boolean); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_session_progress(boolean) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_session_reset(); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_session_reset() TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_session_setup(text); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_session_setup(text) TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_xact_reset(); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_xact_reset() TO azure_pg_admin;


--
-- Name: FUNCTION pg_replication_origin_xact_setup(pg_lsn, timestamp with time zone); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_replication_origin_xact_setup(pg_lsn, timestamp with time zone) TO azure_pg_admin;


--
-- Name: FUNCTION pg_show_replication_origin_status(OUT local_id oid, OUT external_id text, OUT remote_lsn pg_lsn, OUT local_lsn pg_lsn); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_show_replication_origin_status(OUT local_id oid, OUT external_id text, OUT remote_lsn pg_lsn, OUT local_lsn pg_lsn) TO azure_pg_admin;


--
-- Name: FUNCTION pg_stat_reset(); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_stat_reset() TO azure_pg_admin;


--
-- Name: FUNCTION pg_stat_reset_shared(text); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_stat_reset_shared(text) TO azure_pg_admin;


--
-- Name: FUNCTION pg_stat_reset_single_function_counters(oid); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_stat_reset_single_function_counters(oid) TO azure_pg_admin;


--
-- Name: FUNCTION pg_stat_reset_single_table_counters(oid); Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT ALL ON FUNCTION pg_catalog.pg_stat_reset_single_table_counters(oid) TO azure_pg_admin;


--
-- Name: COLUMN pg_config.name; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(name) ON TABLE pg_catalog.pg_config TO azure_pg_admin;


--
-- Name: COLUMN pg_config.setting; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(setting) ON TABLE pg_catalog.pg_config TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.line_number; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(line_number) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.type; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(type) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.database; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(database) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.user_name; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(user_name) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.address; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(address) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.netmask; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(netmask) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.auth_method; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(auth_method) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.options; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(options) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_hba_file_rules.error; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(error) ON TABLE pg_catalog.pg_hba_file_rules TO azure_pg_admin;


--
-- Name: COLUMN pg_replication_origin_status.local_id; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(local_id) ON TABLE pg_catalog.pg_replication_origin_status TO azure_pg_admin;


--
-- Name: COLUMN pg_replication_origin_status.external_id; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(external_id) ON TABLE pg_catalog.pg_replication_origin_status TO azure_pg_admin;


--
-- Name: COLUMN pg_replication_origin_status.remote_lsn; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(remote_lsn) ON TABLE pg_catalog.pg_replication_origin_status TO azure_pg_admin;


--
-- Name: COLUMN pg_replication_origin_status.local_lsn; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(local_lsn) ON TABLE pg_catalog.pg_replication_origin_status TO azure_pg_admin;


--
-- Name: COLUMN pg_shmem_allocations.name; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(name) ON TABLE pg_catalog.pg_shmem_allocations TO azure_pg_admin;


--
-- Name: COLUMN pg_shmem_allocations.off; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(off) ON TABLE pg_catalog.pg_shmem_allocations TO azure_pg_admin;


--
-- Name: COLUMN pg_shmem_allocations.size; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(size) ON TABLE pg_catalog.pg_shmem_allocations TO azure_pg_admin;


--
-- Name: COLUMN pg_shmem_allocations.allocated_size; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(allocated_size) ON TABLE pg_catalog.pg_shmem_allocations TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.starelid; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(starelid) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.staattnum; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(staattnum) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stainherit; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stainherit) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stanullfrac; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stanullfrac) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stawidth; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stawidth) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stadistinct; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stadistinct) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stakind1; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stakind1) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stakind2; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stakind2) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stakind3; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stakind3) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stakind4; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stakind4) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stakind5; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stakind5) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.staop1; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(staop1) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.staop2; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(staop2) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.staop3; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(staop3) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.staop4; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(staop4) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.staop5; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(staop5) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stacoll1; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stacoll1) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stacoll2; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stacoll2) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stacoll3; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stacoll3) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stacoll4; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stacoll4) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stacoll5; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stacoll5) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stanumbers1; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stanumbers1) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stanumbers2; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stanumbers2) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stanumbers3; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stanumbers3) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stanumbers4; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stanumbers4) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stanumbers5; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stanumbers5) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stavalues1; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stavalues1) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stavalues2; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stavalues2) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stavalues3; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stavalues3) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stavalues4; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stavalues4) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_statistic.stavalues5; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(stavalues5) ON TABLE pg_catalog.pg_statistic TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.oid; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(oid) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subdbid; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subdbid) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subname; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subname) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subowner; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subowner) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subenabled; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subenabled) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subconninfo; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subconninfo) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subslotname; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subslotname) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subsynccommit; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subsynccommit) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- Name: COLUMN pg_subscription.subpublications; Type: ACL; Schema: pg_catalog; Owner: postgres
--

GRANT SELECT(subpublications) ON TABLE pg_catalog.pg_subscription TO azure_pg_admin;


--
-- PostgreSQL database dump complete
--

