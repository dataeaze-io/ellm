import React, { useState, useEffect } from 'react';
import './Admin.css';
import axios from "axios";
import { FaEdit, FaTrash } from 'react-icons/fa';
import { ToastContainer, toast } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';
import MultiSelectDropdown from './Multiselectdropdown';
import '@fortawesome/fontawesome-free/css/all.min.css';
import config from "../../config";

const RBACPage = () => {
  const [roles, setRoles] = useState([]);
  const [regulators, setRegulators] = useState([]); 
  const [acls, setAcls] = useState([]); 
  const [error, setError] = useState(false);
  const [isAddRoleOpen, setIsAddRoleOpen] = useState(false);
  const [isAddRegulatorOpen, setIsAddRegulatorOpen] = useState(false); 
  const [isAddACLOpen, setIsAddACLOpen] = useState(false); 
  const [currentView, setCurrentView] = useState('Roles');
  const [userList, setUserList] = useState([]); 
  const [selectedLOBs, setSelectedLOBs] = useState([]); 
  const [rolesList, setRolesList] = useState([]);
  const [regulatorsList, setRegulatorsList] = useState([]);
  const [users, setUsers] = useState([]);
  const [superAdmin, setSuperAdmin] = useState([]);
  const [subscription, setSubscription] = useState([]);
  const [roleTitle, setRoleTitle] = useState('');
  const [roleDescription, setRoleDescription] = useState('');
  const [selectedOperations, setSelectedOperations] = useState([]);
  const [AdminFormLoading, setAdminFormLoading] = useState(false);
  const [selectedRole, setSelectedRole] = useState(null); 
const [isEditMode, setIsEditMode] = useState(false);    
const [selectedRegulator, setSelectedRegulator] = useState(null);
const [regulatorTitle, setRegulatorTitle] = useState('');
const [regulatorDescription, setRegulatorDescription] = useState('');
const [lob, setLob] = useState('');
const [selectedACL, setSelectedACL] = useState(null); 
  const [username, setUsername] = useState('');
  const [role, setRole] = useState('');
  const [regulator, setRegulator] = useState('');
  const [isAddUserOpen, setIsAddUserOpen] = useState(false);
  const [isAddSuperAdminOpen, setIsAddSuperAdminOpen] = useState(false);
  const [superAdminEmail , setSuperAdminEmail] = useState('');
const [userType, setUserType] = useState('add'); 
const [firstName, setFirstName] = useState('');
const [lastName, setLastName] = useState('');
const [email, setEmail] = useState('');
const [selectedUserId, setSelectedUserId] = useState(null);
const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] = useState(false);
const [isDarkMode, setIsDarkMode] = useState(false);
const [token, setToken] = useState(null);
const [operationsList, setOperationsList] = useState([]);
const [lobList, setLobList] = useState([]);
const [selectedRegulators, setSelectedRegulators] = useState([]);
const [searchTerm, setSearchTerm] = useState(''); 
const LOB = ['LOB 1', 'LOB 2', 'LOB 3', 'LOB 4', 'LOB 5'];
const [usedCount, setUsedCount] = useState(0);
const [totalCount, setTotalCount] = useState(0);
const [subscriptionManageOpen, setSubscriptionManageOpen] = useState(false);
const [selectedSubscriptionDetails, setSelectedSubscriptionDetails] = useState(null);

  const fetchUsers = async () => {
    try {
      const response = await fetch(config.USERS_LIST, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json', 
        },
        body: JSON.stringify({}), 
      });
      if (!response.ok) {
        throw new Error(`HTTP error! Status: ${response.status}`);
      }

      const data = await response.json();
      const formattedUserList = data.map((email) => ({
        id: email,
        name: email,
      }));
      // console.log(formattedUserList)
      setUserList(formattedUserList);
    } catch (err) {
      console.error("Error fetching users:", err);
    }
  };
  const handleCloseManageSubscription = () => {
    setSubscriptionManageOpen(false);
  };
  const fetchRoles = async () => {
    try {
      const response = await fetch(config.RBAC_GET_ROLES);
      const data = await response.json();
      setRolesList(data);
    } catch (err) {
      console.error("Error fetching roles:", err);
    }
  };
  
 
  const fetchRegulators = async () => {
    try {
      const response = await fetch(config.RBAC_GET_REGULATORS);
      const data = await response.json();
      setUsedCount(data.existing_regulator_count);
      setTotalCount(parseInt(data.regulator_limit, 10));
      const regulatorsOnly = data.regulators.map(item => item.regulator);
  
      if (currentView === 'User Management' && regulatorsOnly.includes('RBI')) {
        setSelectedRegulators(['RBI']);
      } else {
        setSelectedRegulators([]); 
      }
  
      setRegulatorsList(regulatorsOnly); 
    } catch (err) {
      console.error("Error fetching regulators:", err);
    }
  };
  
const fetchOperations = async () => {
  try {
    const response = await fetch(config.RBAC_GET_OPERATIONS);
    const data = await response.json();
    const modifiedData = data.map(operation => 
      operation === "action" ? "checklist" : operation
    );

    // console.log(modifiedData);
    setOperationsList(modifiedData); 
  } catch (err) {
    console.error("Error fetching operations:", err);
  }
};

const fetchlobs = async () => {
  try {
    const response = await fetch(config.RBAC_GET_LOBS);
    const lobdata = await response.json();

    // console.log(modifiedData);
    setLobList(lobdata); 
  } catch (err) {
    console.error("Error fetching lobs:", err);
  }
};

const fetchSubscription = async () => {
  setAdminFormLoading(true);
  try {
    const response = await fetch(config.SAAS_SUBSCRIPTION);
    const data = await response.json();
    console.log('Fetched subscription data:', data);

    if (data?.subscriptions) {
      setSubscription(data.subscriptions);
    } else {
      console.warn('No subscriptions found in response');
      setSubscription([]);
    }

    setError(false);
  } catch (error) {
    console.error('Error fetching subscription data:', error);
    setError(true);
  }
  setAdminFormLoading(false);
};

  const handleSearch = (value) => {
    setSearchTerm(value.toLowerCase());
  };

  useEffect(() => {
    setSearchTerm('');
    const fetchInitialData = async () => {
      await Promise.all([
        fetchUsers(), 
        fetchRoles(), 
        fetchOperations(),
        fetchRegulators(),
        fetchlobs(),
        fetchSubscription()
      ]);
    };
  
    fetchInitialData(); 
  
    fetchData(); 
  }, [currentView]);
  
  const fetchData = async () => {
    setAdminFormLoading(true);
    try {
        const endpoint = getEndpoint(currentView);
        
        if (currentView === 'Roles') {
            // await fetchOperations(); 
        }

        const response = await fetch(endpoint);
        const data = await response.json();
        console.log('Fetched data:', data);
        const regulatordata = Array.isArray(data) ? data : data?.regulators;

        if (!Array.isArray(data) && !Array.isArray(regulatordata)) {
            setError(true);
            return;
        }

        switch (currentView) {
            case 'Roles':
                setRoles(data);
                break;
            case 'Regulators':
                setRegulators(regulatordata || []);
                break;
            case 'ACL':
                setAcls(data);
                break;
            case 'User Management':
                setUsers(data);
                break;
            case 'Super Admins':
                setSuperAdmin(data);
                break;
            // case 'Subscription':
            //   console.log('Subscription data:', data);
            //   setSubscription(data.subscriptions || []);
            //   console.log('Subscription state:', subscription);
            //     break;
            default:
                setRoles(data); 
                break;
        }
        setError(false);
    } catch (error) {
        console.error(error);
        setError(true);
    }
    setAdminFormLoading(false);
};

  const getEndpoint = (view) => {
    switch (view) {
      case 'Roles': return config.RBAC_GET_ROLES;
      case 'Regulators': return config.RBAC_GET_REGULATORS;
      case 'ACL': return config.RBAC_GET_ACL_RULES;
      case 'User Management': return config.USER_DETAILS;
      case 'Super Admins': return config.RBAC_GET_SUPER_ADMINS;
      // case 'Subscription': return config.SAAS_SUBSCRIPTION;
      default: return config.RBAC_GET_ROLES;
    }
  };

  useEffect(() => {
    console.log("Subscription updated:", subscription);
  }, [subscription]);

  const hardcodedResponse = {
    subscriptions: [
      {
        allowedCustomerOperations: ["Delete", "Read", "Update"],
        autoRenew: false,
        beneficiary: {
          emailId: "sharad.ugalmugle@dataeaze.io",
        },
        created: "2025-01-23T05:34:53.4925485Z",
        id: "df3544af-27b9-4ac2-cc2d-933f0f7bcdee",
        name: "complieaze_saas_test",
        planId: "complieaze_saas_plan_id12345",
        saasSubscriptionStatus: "Unsubscribed",
        term: {
          endDate: "2025-02-22T00:00:00Z",
          startDate: "2025-01-23T00:00:00Z",
        },
      },
      {
        allowedCustomerOperations: ["Delete", "Read", "Update"],
        autoRenew: false,
        beneficiary: {
          emailId: "pratik.sakhare@dataeaze.io",
        },
        created: "2025-05-19T11:24:14.8509809Z",
        id: "ae9a2dce-0196-4f5a-df2a-f6b174b204a6",
        name: "Complieaze-test-subscription_13",
        planId: "complieaze_saas_test_plan_2",
        saasSubscriptionStatus: "Subscribed",
        term: {
          endDate: "2025-06-18T00:00:00Z",
          startDate: "2025-05-19T00:00:00Z",
        },
      },
    ],
  };
  
  const fetchUserList = async () => {
    try {
      const response = await fetch(config.USERS_LIST);
      const data = await response.json();
      setUserList(data);
    } catch (error) {
      console.error('Failed to fetch user list:', error);
    }
  };
  const handleAddRoleClick = () => {
    setRoleTitle('');
    setIsEditMode(false); 
    setRoleDescription('');
    setSelectedOperations([]);
    setIsAddRoleOpen(true);
    setIsAddRegulatorOpen(false); 
    setIsAddACLOpen(false);
  };

  const handleAddRegulatorClick = () => {
    if (usedCount >= totalCount) {
      toast.error(`Regulator add limit exceeded.`);
      return;
    }
    toast.info(`${usedCount} Regulators added out of ${totalCount}`);
    setRegulatorTitle('');
    setIsEditMode(false); 
    setRegulatorDescription('');
    setLob([]);
    setSelectedLOBs([]);
    setIsAddRegulatorOpen(true);
    setIsAddRoleOpen(false); 
    setIsAddACLOpen(false);
  };

  const handleAddACLClick = () => {
    setUsername('');
    setIsEditMode(false); 
    setRole('');
    setLob([]);
    setSelectedRegulators([]);
    setRegulator('');
    setIsAddACLOpen(true);
    setIsAddRoleOpen(false); 
    setIsAddRegulatorOpen(false);
  };

  const handleCloseAddRole = () => {
    setIsAddRoleOpen(false);
  };

  const handleCloseAddRegulator = () => {
    setIsAddRegulatorOpen(false);
    setSelectedLOBs([]);
  };
  const handleRegulatorSelect = (regulator) => {
    if (!selectedRegulators.includes(regulator)) {
      setSelectedRegulators([...selectedRegulators, regulator]);
    }
  };
  
  const handleCloseAddACL = () => {
    setIsAddACLOpen(false);
    setIsEditMode(false);
    setUsername('');
    setRole('');
    setRegulator('');
    setSelectedACL(null);
  };

  const handleLOBSelect = (selectedOptions) => {
    // console.log('Selected LOBs:', selectedOptions);  
    setSelectedLOBs(selectedOptions);
  };
  
  const handleRemoveRegulator = (regulator) => {
    setSelectedRegulators(selectedRegulators.filter(item => item !== regulator));
  };
  
  const Chip = ({ label, onRemove }) => (
    <div className="chip">
      {label}
      <span className="remove-chip" onClick={onRemove}>
        &times; 
      </span>
    </div>
  );

  const handleRemoveLOB = (lobToRemove) => {
    setSelectedLOBs(selectedLOBs.filter((lob) => lob !== lobToRemove));
  };
  const handleOperationsSelect = (selectedOperation) => {
    if (selectedOperation && !selectedOperations.includes(selectedOperation)) {
      setSelectedOperations([...selectedOperations, selectedOperation]);
    }
  };

  const handleRemoveOperation = (operationToRemove) => {
    setSelectedOperations(selectedOperations.filter(op => op !== operationToRemove));
  };
  
  const handleAddUser = () => {
    handleCloseAddUser(); 
  };

  const handleAddUserClick = () => {
    setFirstName('');
    setLastName('');
    setEmail('');
    setIsEditMode(false);
    setUserType('addUser');
    setIsAddUserOpen(true);
    setSelectedLOBs([]);
};

const handleSuperAdminClick = () => {
  setSuperAdminEmail('');
  setIsEditMode(false);
  setIsAddSuperAdminOpen(true);
};

const handleInviteUserClick = () => {
    setEmail('');
    setIsEditMode(false);
    setUserType('inviteUser');
    setIsAddUserOpen(true);
};

const handleEditUser = (user) => {
    setFirstName(user.firstname);
    setLastName(user.lastname)
    setEmail(user.user_name);
    setIsEditMode(true);
    setSelectedUserId(user.user_id);
    setIsAddUserOpen(true);
};
const handleEditSuperAdmin = (superadmin) => {
  setSuperAdminEmail(superadmin.username);
  setIsEditMode(true);
  setIsAddSuperAdminOpen(true);
};

const handleCloseAddUser = () => {
    setIsAddUserOpen(false);
    setFirstName('');
    setLastName('');
    setEmail('');
    setSelectedUserId(null);
    setIsEditMode(false);
};

const handleCloseAddSuperAdmin =() =>{
  setIsAddSuperAdminOpen(false);
  setSuperAdminEmail('')
}
const handleAddOrEditUser = async () => {

  if (!email || !role || selectedRegulators.length === 0) {
    toast.error("Please provide the email for the invite.");
    return;
  }

  setIsAddUserOpen(false);
  setAdminFormLoading(true);
  const formattedRegulators = selectedRegulators.join(',');
  try {
    const url = isEditMode ? config.EDIT_USER : config.INVITE_USER;
    const payload = isEditMode
      ? {
          email_id: email,
          user_id: selectedUserId ,
          lob:selectedLOBs,
          role: role,
          regulators: formattedRegulators,  
        }
      : {
          email_id: email,
          lob:selectedLOBs,
          role: role,
          regulators: formattedRegulators,  

        };
    const method = 'POST';

    const response = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const responseData = await response.json(); 

    if (response.ok) {
      if (responseData.status === "existing_user") {
        toast.error("User already exists.");
      } else {
        handleCloseAddUser();
        fetchData(); 
        toast.success(isEditMode ? 'User edited successfully!' : 'User invited successfully!');
      }
    } else {
      toast.error(isEditMode ? 'User not edited. Please try again.' : 'User not invited. Please try again.');
    }
  } catch (error) {
    toast.error(isEditMode ? 'User not edited. Please try again.' : 'User not invited. Please try again.');
  } finally {
    setAdminFormLoading(false);
  }
};


const handleOperationChange = (e) => {
  const { value } = e.target;
  setSelectedOperations((prevOperations) =>
    prevOperations.includes(value)
      ? prevOperations.filter((operation) => operation !== value)
      : [...prevOperations, value]
  );
};

const ConfirmationToast = ({ onConfirm, onCancel, message }) => (
  <div>
    <p>{message}</p>
    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
      <button style={{ backgroundColor: '#f05a5a', color: 'white',padding:'10px',border: 'none', borderRadius: '30px' }} onClick={onConfirm}>Confirm</button>
      <button style={{ backgroundColor: 'grey', color: 'white',padding:'10px',border: 'none', borderRadius: '30px' }} onClick={onCancel}>Cancel</button>
    </div>
  </div>
);

const confirmDelete = (message) =>
  new Promise((resolve) => {
    toast(
      <ConfirmationToast 
        onConfirm={() => {
          resolve(true);
          toast.dismiss();
        }}
        onCancel={() => {
          resolve(false);
          toast.dismiss();
        }}
        message={message} 
      />, 
      { autoClose: false, closeOnClick: false }
    );
  });


  const handleDeleteRole = async (roleId) => {
    const isConfirmed = await confirmDelete('Do you really want to delete this role?');
    if (isConfirmed) {
      setAdminFormLoading(true);
      try {
        const response = await fetch(config.RBAC_DELETE_ROLE, {
          method: 'POST', 
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ role_id: roleId }),
        });
  
        if (response.ok) {
          toast.success('Role deleted successfully!');
          fetchData(); 
        } else {
          toast.error('Role not deleted. Please try again.');
        }
      } catch (error) {
        toast.error('Role not deleted. Please try again.');
      }
      setAdminFormLoading(false);
    } else {
      toast.info('Deletion canceled.');
    }
  };
  

  const handleDeleteRegulator = async (regulatorId) => {
    const isConfirmed = await confirmDelete('Do you really want to delete this regulator?');
    if (isConfirmed) {
      setAdminFormLoading(true);
      try {
        const response = await fetch(config.RBAC_DELETE_REGULATOR, {
          method: 'POST', 
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ regulator_id: regulatorId }),
        });
  
        if (response.ok) {
          toast.success('Regulator deleted successfully!');
          fetchData(); 
        } else {
          toast.error('Regulator not deleted. Please try again.');
        }
      } catch (error) {
        toast.error('Regulator not deleted. Please try again.');
      }
      setAdminFormLoading(false);
    } else {
      toast.info('Deletion canceled.');
    }
  };
  

const handleDeleteAcl = async (aclId) => {
  const isConfirmed = await confirmDelete('Do you really want to delete this ACL?');
  if (isConfirmed) {
    setAdminFormLoading(true);
    try {
      const response = await fetch(config.RBAC_DELETE_ACL_RULE, {
        method: 'POST', 
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ acl_id: aclId }),
      });

      if (response.ok) {
        toast.success('ACL deleted successfully!');
        fetchData(); 
      } else {
        toast.error('ACL not deleted. Please try again.');
      }
    } catch (error) {
      toast.error('ACL not deleted. Please try again.');
    }
    setAdminFormLoading(false);
  } else {
    toast.info('Deletion canceled.');
  }
};


const handleDeleteUser = async (userId) => {
  const isConfirmed = await confirmDelete('Do you really want to delete this user?');
  if (isConfirmed) {
    setAdminFormLoading(true);
    try {
      const response = await fetch(config.DELETE_USER, {
        method: 'POST', 
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId }),
      });

      if (response.ok) {
        toast.success('User deleted successfully!');
        fetchData(); 
      } else {
        toast.error('User not deleted. Please try again.');
      }
    } catch (error) {
      toast.error('User not deleted. Please try again.');
    }
    setAdminFormLoading(false);
  } else {
    toast.info('Deletion canceled.');
  }
};


const handleDeleteSuperAdmin = async (superAdminId) => {
  const isConfirmed = await confirmDelete('Do you really want to delete this super admin?');
  if (isConfirmed) {
    setAdminFormLoading(true);
    try {
      const response = await fetch(config.RBAC_DELETE_SUPER_ADMIN, {
        method: 'POST', 
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: superAdminId }),
      });

      if (response.ok) {
        toast.success('Super Admin deleted successfully!');
        fetchData(); 
      } else {
        toast.error('Super Admin not deleted. Please try again.');
      }
    } catch (error) {
      toast.error('Super Admin not deleted. Please try again.');
    }
    setAdminFormLoading(false);
  } else {
    toast.info('Deletion canceled.');
  }
};


const handleAddOrEditRole = async () => {
  if (!roleTitle || !roleDescription || selectedOperations.length === 0) {
    toast.error("Please fill all fields and select at least one operation.");
    return;
  }

  const formattedOperations = selectedOperations
    .map(operation => operation === "checklist" ? "action" : operation)
    .join(',');

  const payload = {
    role: roleTitle,                    
    description: roleDescription,        
    operations: formattedOperations  
  };

  setIsAddRoleOpen(false);
  setAdminFormLoading(true);

  try {
    const url = isEditMode
      ? config.RBAC_EDIT_ROLE   
      : config.RBAC_ADD_ROLE;  

    const method = 'POST';
    const editPayload = isEditMode
      ? { ...payload, role_id: selectedRole.role_id } 
      : payload;

    const response = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(editPayload),
    });

    if (response.ok) {
      setRoleTitle('');
      setRoleDescription('');
      setSelectedOperations([]);
      setIsEditMode(false);
      fetchData();
      toast.success(isEditMode ? 'Role edited successfully!' : 'Role added successfully!');
    } else {
      const errorData = await response.json(); 
      if (errorData.error === "Duplicate role entry. Role must be unique.") {
        toast.error("Duplicate role entry. Role must be unique.");
      } else {
        throw new Error();
      }
    }
  } catch (error) {
    toast.error(isEditMode ? 'Role not edited. Please try again.' : 'Role not added. Please try again.');
  } finally {
    setAdminFormLoading(false);  
  }
};


const handleAddOrEditRegulator = async () => {
  if (!regulatorTitle || !regulatorDescription || selectedLOBs.length === 0) {
    toast.error("Please fill all fields.");
    return;
  }

  const lobString = Array.isArray(selectedLOBs) ? selectedLOBs.join(',') : '';  

  const payload = {
    regulator: regulatorTitle,                    
    LOB: lobString,   
    description: regulatorDescription,
  };

  setIsAddRegulatorOpen(false);
  setAdminFormLoading(true);

  try {
    const url = isEditMode ?config.RBAC_EDIT_REGULATOR : config.RBAC_ADD_REGULATOR;
    const method = 'POST'; 
    const editPayload = isEditMode
      ? { ...payload, regulator_id: selectedRegulator.regulator_id } 
      : payload;

    const response = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(editPayload),
    });

    const responseData = await response.json(); 

    if (response.ok) {
      setRegulatorTitle('');
      setRegulatorDescription('');
      setLob('');
      setIsAddRegulatorOpen(false);
      setIsEditMode(false);
      fetchData(); 
      toast.success(isEditMode ? 'Regulator edited successfully!' : 'Regulator added successfully!');
    } else {
      if (responseData.error === "A regulator with the same Title already exists") {
        toast.error("A regulator with the same Title already exists");
      } else {
        toast.error(isEditMode ? 'Regulator not edited. Please try again.' : 'Regulator not added. Please try again.');
      }
      console.error('Error Response:', responseData); 
    }
  } catch (error) {
    setRegulatorTitle('');
    setRegulatorDescription('');
    setLob('');
    setIsAddRegulatorOpen(false);
    setIsEditMode(false);
    fetchData();
    console.error('Error:', error); 
    toast.error(isEditMode ? 'Regulator not edited. Please try again.' : 'Regulator not added. Please try again.');
  } finally {
    setAdminFormLoading(false); 
  }
};

  const handleSelectionChange = (newSelections, type) => {
    switch (type) {
      case 'operations':
        setSelectedOperations(newSelections);
        break;
      case 'LOBs':
        setSelectedLOBs(newSelections);
        break;
      case 'regulators':
        // if (currentView === 'User Management') {
        //   if (!newSelections.includes('RBI')) {
        //     newSelections = [...newSelections, 'RBI'];
        //   }
        // }
        setSelectedRegulators(newSelections);
        break;
      default:
        break;
    }
  };
  const [userDetails, setUserDetails] = useState(null);
  useEffect(() => {
    const fetchUserDetails = async () => {
      try {
        const response = await axios.get(config.GET_USERNAME_API);
        const data = response.data;
        setUserDetails(data);
      } catch (error) {
        console.error('Error fetching user details:', error);
      }
    };
    fetchUserDetails();
  }, []);
  const handleAddOrEditACL = async () => {
    if (!username || !role || selectedRegulators.length === 0) {
      toast.error("Please fill all fields.");
      return;
    }
    const formattedRegulators = selectedRegulators.join(',');
    const payload = {
      username: username,
      role: role,
      regulators: formattedRegulators,  
    };
    setIsAddACLOpen(false);
    setAdminFormLoading(true);
  
    try {
      const url = isEditMode
        ? config.RBAC_EDIT_ACL_RULE
        : config.RBAC_ADD_ACL_RULE;
  
      const method = isEditMode ? 'POST' : 'POST';
      const editPayload = isEditMode
        ? { ...payload, acl_id: selectedACL.acl_id }
        : payload;
  
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editPayload),
      });
      const result = await response.json();
  
      if (response.ok) {
        if (result.message && result.message.includes("User already has full access.")) {
          toast.error("The user already has full access.");
        } else
        setUsername('');
        setRole('');
        setSelectedRegulators([]); 
        setIsAddACLOpen(false);
        setIsEditMode(false);
        fetchData(); 
        toast.success(isEditMode ? 'ACL edited successfully!' : 'ACL added successfully!');
      } else {
        toast.error(isEditMode ? 'ACL not edited. Please try again.' : 'ACL not added. Please try again.');
      }
    } catch (error) {
      toast.error(isEditMode ? 'ACL not edited. Please try again.' : 'ACL not added. Please try again.');
    } finally {
      setAdminFormLoading(false);
    }
  };

  const handleAddOrEditSuperAdmin = async () => {
    if (!superAdminEmail) {
      toast.error("Please fill in the email.");
      return;
    }
  
    setIsAddSuperAdminOpen(false);
    setAdminFormLoading(true);
  
    try {
      const url = isEditMode
        ? config.RBAC_EDIT_SUPER_ADMIN
        : config.RBAC_ADD_SUPER_ADMIN;
      
      const method = 'POST';
      let payload;
      if (isEditMode) {
        const response = await fetch(config.USER_DETAILS);
        const users = await response.json();
        const selectedUser = users.find((user) => user.user_name === superAdminEmail);
  
        if (!selectedUser) {
          toast.error('User not found.');
          setAdminFormLoading(false);
          return;
        }
  
        payload = {
          user_id: selectedUser.user_id,
          email_id: superAdminEmail,
        };
      } else {
        payload = {
          email_id: superAdminEmail,
        };
      }
  
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
  
      const result = await response.json(); 
  
      if (response.ok) {
        if (result.message && result.message.includes("is already a Super Admin")) {
          toast.error(`User ${superAdminEmail} is already a super admin.`);
        } else {
          setSuperAdminEmail('');
          setIsAddSuperAdminOpen(false);
          setIsEditMode(false);
          fetchData();
          toast.success(isEditMode ? 'Super Admin edited successfully!' : 'Super Admin added successfully!');
        }
      } else {
        toast.error(isEditMode ? 'Super Admin not edited. Please try again.' : 'Super Admin not added. Please try again.');
      }
    } catch (error) {
      toast.error(isEditMode ? 'Super Admin not edited. Please try again.' : 'Super Admin not added. Please try again.');
    } finally {
      setAdminFormLoading(false);
    }
  };
  
  const handleOpenAddACL = () => {
    setUsername('');
    setRole('');
    setRegulator('');
    setIsEditMode(false);
    setIsAddACLOpen(true);
  };
  const handleGenerateToken = () => {
    setAdminFormLoading(true);
    fetch(config.GENERATE_TOKEN, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({})
    })
      .then(response => response.json())
      .then(data => {
        const token = data.token;
        setToken(token); 
        setError(null); 
      })
      .catch(error => {
        console.error('Failed to generate token:', error);
        setError('Failed to generate token. Please try again.'); 
      })
      .finally(() => {
        setAdminFormLoading(false); 
      });
  };
  const handleEditAcl = (acl) => {
    setSelectedACL(acl);
  setUsername(acl.username); 
  setRole(acl.role[0] || ""); 
  setSelectedRegulators(acl.regulator || []); 
  setIsEditMode(true);
  setIsAddACLOpen(true);
};
const toggleUserProfileDropdown = () => {
  setIsUserProfileDropdownOpen(!isUserProfileDropdownOpen);
};

const [isSuperAdmin, setIsSuperAdmin] = useState(false);
const [isAuditAdmin, setIsAuditAdmin] = useState(false);

  useEffect(() => {
    // Fetch super admin status
    axios
      .get(config.RBAC_IS_SUPER_ADMIN)
      .then((response) => {
        setIsSuperAdmin(response.data.is_super_admin);
      })
      .catch((error) => {
        console.error("Error fetching super admin status:", error);
      });
  }, []);

  useEffect(() => {
      // Fetch audit admin status
      axios
        .get(config.RBAC_IS_AUDIT_ADMIN)
        .then((response) => {
          setIsAuditAdmin(response.data.is_audit_admin);
        })
        .catch((error) => {
          console.error("Error fetching super admin status:", error);
        });
    }, []);
  
const handleUserOptionClick = async (option) => {
  switch (option) {
    case 'Logout':
      try {
        const authTypeResponse = await fetch(config.LOGOUT_TYPE, {
          method: 'POST',
          credentials: 'include',
        });
        if (!authTypeResponse.ok) {
          throw new Error('Failed to get authentication type');
        }

        const authTypeData = await authTypeResponse.json();
        const authType = authTypeData.authentication_type;
        let logoutUrl;
        if (authType === 'Microsoft') {
          logoutUrl = config.MICROSOFT_LOGOUT;
        } else if (authType === 'Google') {
          logoutUrl = config.GOOGLE_LOGOUT;
        } else {
          throw new Error('Unknown authentication type');
        }

        const response = await fetch(logoutUrl, {
          method: 'GET',
          credentials: 'include',
        });
        if (response.ok) {
          window.location.href = config.LOGIN_PAGE;
        } else {
          console.error('Logout failed:', response);
        }
      } catch (error) {
        console.error('There was an error logging out', error);
      }
      break;
   
    case 'Prompt':
      window.location.href =config.CHAT_PAGE;
      break;
    
    case 'Admin':
      window.location.href = config.ADMIN_PAGE;
      break;
    case 'Audit Dashboard':
      window.location.href = config.AUDIT_DASHBOARD_PAGE;
      break;

    case 'Browse':
      setIsDarkMode(false);
      break;

    // case 'Multiple Regulator':
    //   setIsUserProfileDropdownOpen(false);
    //   setShowRegulatorForm(true);
    //   break;

    default:
      break;
  }
};
const handleCopyToken = () => {
  navigator.clipboard.writeText(token)
    .then(() => {
      alert('Token copied to clipboard!');
    })
    .catch((err) => {
      console.error('Could not copy token: ', err);
    });
};

const handleRegenerateToken = () => {
  fetch(config.GENERATE_TOKEN, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({})
  })
    .then(response => response.json())
    .then(data => {
      const newToken = data.token;
      setToken(newToken); 
    })
    .catch(error => {
      console.error('Failed to regenerate token:', error);
    });
};

const [sortConfig, setSortConfig] = useState({ key: '', direction: '' });

const handleSort = (key) => {
  let direction = 'ascending';
  if (sortConfig.key === key && sortConfig.direction === 'ascending') {
    direction = 'descending';
  }
  setSortConfig({ key, direction });
};

const sortedData = (data, key) => {
  if (!key) return data;
  
  return [...data].sort((a, b) => {
    if (a[key] < b[key]) {
      return sortConfig.direction === 'ascending' ? -1 : 1;
    }
    if (a[key] > b[key]) {
      return sortConfig.direction === 'ascending' ? 1 : -1;
    }
    return 0;
  });
};
const handleSubscriptionManageClick = async (subscriptionId) => {
  try {
    const response = await fetch(`/get_subscription/${subscriptionId}`);
    const data = await response.json();
    setSelectedSubscriptionDetails(data);
    setSubscriptionManageOpen(true);
  } catch (error) {
    console.error("Failed to fetch subscription details:", error);
  }
  setSubscriptionManageOpen(true);
};


const renderTableContent = () => {
  const sortedRoles = sortedData(roles, 'role');
  const sortedRegulators = sortedData(regulators, 'regulator');
  const sortedACL = sortedData(acls, 'username');
  const sortedUsers = sortedData(users, 'user_name');
  const sortedSuperAdmin = sortedData(superAdmin, 'username');
  console.log(subscription)
  const sortedSubscriptions = sortedData(subscription, 'name');
  console.log(sortedSubscriptions)

  if (currentView === 'Roles') {
    return sortedRoles.filter((role) =>
      role.role.toLowerCase().includes(searchTerm) || role.description.toLowerCase().includes(searchTerm)
    ).map((role, index) => (
      <tr key={index}>
        <td>{role.role}</td>
        <td>
        <div className="chips-container">
          {role.operations?.map((operation, opIndex) => {
            const isEven = opIndex % 2 === 0;
            const chipClass = isEven ? 'read-chip' : 'write-chip';
            const displayOperation = operation === 'action' ? 'checklist' : operation;
            return (
              <span key={opIndex} className={`chip ${chipClass}`}>
                {displayOperation === '*' ? 'Full Access' : displayOperation}
              </span>
            );
          })}
        </div>
        </td>
        <td>{role.description}</td>
        <td>
          <div className="action-buttons">
            <button
              className="edit-button"
              onClick={() => {
                setSelectedRole(role);
                setRoleTitle(role.role);
                setRoleDescription(role.description);
                const updatedOperations = role.operations.map((operation) =>
                  operation === 'action' ? 'checklist' : operation
                );
                setSelectedOperations(updatedOperations);
                setIsAddRoleOpen(true);
                setIsEditMode(true);
              }}
            >
              <img src="/edit.png" alt="Edit" className="action-icon" />
            </button>
            <button
              className="delete-button"
              onClick={() => handleDeleteRole(role.role_id)}
            >
              <img src="/delete.png" alt="delete" className="action-icon" />
            </button>
          </div>
        </td>
      </tr>
    ));
  }

  if (currentView === 'Regulators') {
    return sortedRegulators.filter((regulator) =>
      regulator.regulator.toLowerCase().includes(searchTerm) || regulator.description.toLowerCase().includes(searchTerm)
    ).map((regulator, index) => (
      <tr key={index}>
        <td>{regulator.regulator}</td>
        <td>
          {/* <div className="chips-container">
            {regulator.lob?.split(',').map((lob, i) => (
              <span key={i} className="chip lob-chip">{lob.trim()}</span> 
            ))}
          </div> */}
          <div className="chips-container">
              {regulator.lob?.split(',').map((lob, i) => {
                const isEven = i % 2 === 0;
                const chipClass = isEven ? 'read-chip' : 'write-chip'; 
                return (
                  <span key={i} className={`chip ${chipClass}`}>
                    {lob.trim()}
                  </span>
                );
              })}
            </div>

        </td>
        <td>{regulator.description}</td>
        <td>
          <div className="action-buttons">
            <button
              className="edit-button"
              onClick={() => {
                setSelectedRegulator(regulator);
                setRegulatorTitle(regulator.regulator);
                const lobArray = Array.isArray(regulator.lob) ? regulator.lob : regulator.lob.split(',');
                setSelectedLOBs(lobArray);
                setRegulatorDescription(regulator.description);
                setIsAddRegulatorOpen(true);
                setIsEditMode(true);
                // console.log(selectedLOBs)
                // console.log(setSelectedLOBs)
              }}
            >
              <img src="/edit.png" alt="Edit" className="action-icon" />
            </button>
            <button
              className="delete-button"
              onClick={() => handleDeleteRegulator(regulator.regulator_id)}
            >
              <img src="/delete.png" alt="delete" className="action-icon" />
            </button>
          </div>
        </td>
      </tr>
    ));
  }

  if (currentView === 'ACL') {
    return sortedACL.filter((acl) =>
      (acl.username?.toLowerCase() || '').includes(searchTerm) 
    ).map((acl, index) => (
      <tr key={index}>
        <td>{acl.username}</td>
        <td> 
           <div className="chips-container">
              {acl.lob?.split(',').map((lob, i) => {
                const isEven = i % 2 === 0;
                const chipClass = isEven ? 'read-chip' : 'write-chip'; 
                return (
                  <span key={i} className={`chip ${chipClass}`}>
                    {lob.trim()}
                  </span>
                );
              })}
            </div>
          </td>
        <td>
          <div className="chips-container">
            {acl.regulator.map((regulator, i) => {
              const isEven = i % 2 === 0;
              const chipClass = isEven ? 'read-chip' : 'write-chip'; 
              return (
                <span key={i} className={`chip ${chipClass}`}>
                  {regulator}
                </span>
              );
            })}
          </div>

        </td>
        <td>{acl.role.join(', ')}</td> 
        <td>
          <div className="action-buttons">
            <button className="edit-button" onClick={() => handleEditAcl(acl)}>
              <img src="/edit.png" alt="Edit" className="action-icon" />
            </button>
            <button className="delete-button" onClick={() => handleDeleteAcl(acl.acl_id)}>
              <img src="/delete.png" alt="delete" className="action-icon" />
            </button>
          </div>
        </td>
      </tr>
    ));
  }

  if (currentView === 'User Management') {
    return sortedUsers.filter((user) =>
      (user.user_name?.toLowerCase() || '').includes(searchTerm) || (user.firstname?.toLowerCase() || '').includes(searchTerm)
    ).map((user, index) => {
      const fullName = `${user.firstname || ''} ${user.lastname || ''}`.trim() || 'Unknown Name';
      return (
        <tr key={index}>
          <td>{fullName}</td>
          <td>{user.user_name}</td>
          <td>
            <div className="chips-container">
              {user.lob?.split(',').map((lob, i) => {
                const isEven = i % 2 === 0;
                const chipClass = isEven ? 'read-chip' : 'write-chip'; 
                return (
                  <span key={i} className={`chip ${chipClass}`}>
                    {lob.trim()}
                  </span>
                );
              })}
            </div>
          </td>
          <td>{user.invitation_status}</td>
          <td>{user.creation_ts}</td>
          <td>
            <div className="action-buttons">
              <button className="delete-button" onClick={() => handleDeleteUser(user.user_id)}>
                <img src="/delete.png" alt="delete" className="action-icon" />
              </button>
            </div>
          </td>
        </tr>
      );
    });
  }
  

  if (currentView === 'Super Admins') {
    return sortedSuperAdmin.filter((superadmin) =>
      (superadmin.username?.toLowerCase() || '').includes(searchTerm)
    ).map((superadmin, index) =>(
        <tr key={index}>
          <td>{superadmin.username}</td>
          <td>
            <div className="action-buttons">
              {/* <button className="edit-button" onClick={() => handleEditSuperAdmin(superadmin)} disabled={true}>
                <img src="/edit.png" alt="Edit" className="action-icon" />
              </button> */}
              <button className="delete-button" onClick={() => handleDeleteSuperAdmin(superadmin.acl_id)}>
                <img src="/delete.png" alt="delete" className="action-icon" />
              </button>
            </div>
          </td>
        </tr>
    ));
  }

  // if (currentView === 'Subscription') {
  //   return sortedSubscriptions.filter((sub) =>
  //     (sub.beneficiary?.emailId?.toLowerCase() || '').includes(searchTerm)
  //   ).map((sub, index) => (
  //     <tr key={index}>
  //       <td>{sub.beneficiary?.emailId || 'N/A'}</td>
  //       <td>{sub.name || 'N/A'}</td>
  //       <td>{sub.planId || 'N/A'}</td>
  //       <td>
  //         <div className="chips-container">
  //           {sub.allowedCustomerOperations?.map((op, i) => {
  //             const isEven = i % 2 === 0;
  //             const chipClass = isEven ? 'read-chip' : 'write-chip';
  //             return (
  //               <span key={i} className={`chip ${chipClass}`}>
  //                 {op}
  //               </span>
  //             );
  //           })}
  //         </div>
  //       </td>
  //       <td>{sub.autoRenew ? 'Yes' : 'No'}</td>
  //       <td>{new Date(sub.created).toLocaleDateString()}</td>
  //       <td>
  //         <div className="action-buttons">
  //           <button className="delete-button" onClick={() => handleDeleteSuperAdmin(sub.id)}>
  //             <img src="/delete.png" alt="delete" className="action-icon" />
  //           </button>
  //         </div>
  //       </td>
  //     </tr>
  //   ));
  // }
  if (currentView === 'Subscription') {
    console.log(sortedSubscriptions)
    const subscriptions = sortedSubscriptions?.subscriptions || [];

  
    const filtered = sortedSubscriptions.filter((sub) =>
      (sub.beneficiary?.emailId?.toLowerCase() || '').includes(searchTerm.toLowerCase())
    );
  
    return filtered.map((sub, index) => (
      <tr key={index}>
        <td>{sub.beneficiary?.emailId || 'N/A'}</td>
        <td>{sub.name || 'N/A'}</td>
        <td>{sub.planId || 'N/A'}</td>
        <td>{sub.saasSubscriptionStatus || 'N/A'}</td>
        {/* <td>{sub.autoRenew ? 'Yes' : 'No'}</td>
        <td>{sub.saasSubscriptionStatus || 'N/A'}</td> */}
        <td>{new Date(sub.term?.startDate).toLocaleDateString()}</td>
        <td>{new Date(sub.term?.endDate).toLocaleDateString()}</td>
        <td>{sub.token_usage || '0'}</td>

        {/* <td>{new Date(sub.created).toLocaleDateString()}</td> */}
        <td>
          <div className="action-buttons" >
            <button className='manage-btn' onClick={() =>  handleSubscriptionManageClick(sub.id)}>
             Manage
            </button>
          </div>
        </td>
      </tr>
    ));
  }
  

  return null;
};


  
  return (
    <>
    <div className="rbac-container">
      <div className='complieaze-header'>
        <div className='admin-complieaze-logo'>
          <a href="https://complieaze.ai" target="_blank" rel="noopener noreferrer">
            <div className="logo">
              <span style={{ color: "#3F9BA1" }}>Compli</span>
              <span style={{ color: "#000" }}>eaze</span>
            </div>
          </a>
          <h2 className="titlee">Regulatory compliance assistant</h2>
        </div>
        {/* <div className="user-profile-container">
                    <button id="profile-btn" className="user-profile-button" type="button" onClick={toggleUserProfileDropdown}>
                      <div className="user-profile-image">
                        <img src={process.env.PUBLIC_URL + '/account_circle.png'} alt="User Profile" />
                      </div>
                    </button>
                    {isUserProfileDropdownOpen && (
                      <div className="user-profile-dropdown">
                        <div onClick={() => handleUserOptionClick('Logout')}>Logout</div>
                        <div onClick={() => handleUserOptionClick('Prompt')}>Prompt</div>
                      </div>
                    )}
                  </div> */}
                  <div className='admin-header-text'>
                    <h3>Admin Page</h3>
                  </div>
                  <div className="user-profile-container">
                {userDetails ? (
                  <>
                    {/* <span className="user-name">
                      {userDetails.firstname}{" "}{userDetails.lastname}
                    </span> */}
                    <button
                      id="profile-btn"
                      className="user-profile-button"
                      type="button"
                      onClick={toggleUserProfileDropdown}
                    >
                      <div className="user-profile-initials">
                        {userDetails.firstname[0].toUpperCase()}
                        {userDetails.lastname[0].toUpperCase()}
                      </div>
                      <div className="user-tooltip">
                              {userDetails.firstname} {userDetails.lastname}
                            </div>
                    </button>
                  </>
                ) : (
                  <button
                    id="profile-btn"
                    className="user-profile-button"
                    type="button"
                    onClick={toggleUserProfileDropdown}
                  >
                    <div className="user-profile-initials">--</div>
                  </button>
                )}
                
                {isUserProfileDropdownOpen && (
                  <div className="user-profile-dropdown">
                    <div onClick={() => handleUserOptionClick("Logout")}>
                      Logout
                    </div>
                      <div onClick={() => handleUserOptionClick("Prompt")}>
                        Prompt
                      </div>
                      {(isSuperAdmin || isAuditAdmin) && (
                      <div onClick={() => handleUserOptionClick("Audit Dashboard")}>
                        Audit Dashboard
                      </div>
                    )}
                  </div>
                )}
              </div>
      </div>

      <div className="admin-body-container">
        <aside className="sidebar">
        <nav className="sidebar-menu">
            <button
                className={`sidebar-button ${currentView === 'Roles' ? 'active' : ''}`}
                onClick={() => setCurrentView('Roles')}
            >
                Roles
            </button>
            <button
                className={`sidebar-button ${currentView === 'Regulators' ? 'active' : ''}`}
                onClick={() => setCurrentView('Regulators')}
            >
                Regulators
            </button>
            <button
                className={`sidebar-button ${currentView === 'ACL' ? 'active' : ''}`}
                onClick={() => setCurrentView('ACL')}
            >
                Access Control(ACL)
            </button>
            <button
                className={`sidebar-button ${currentView === 'User Management' ? 'active' : ''}`}
                onClick={() => setCurrentView('User Management')}
            >
                User Management
            </button>
            <button
                className={`sidebar-button ${currentView === 'Super Admins' ? 'active' : ''}`}
                onClick={() => setCurrentView('Super Admins')}
            >
                Super Admins
            </button>
            <button
                className={`sidebar-button ${currentView === 'Generate Token' ? 'active' : ''}`}
                onClick={() => {setCurrentView('Generate Token');
                  handleGenerateToken(); 
                }}
            >
                Generate Token
            </button>
            <button
                className={`sidebar-button ${currentView === 'Subscription' ? 'active' : ''}`}
                onClick={() => {setCurrentView('Subscription');
                }}
            >
                Subscription
            </button>
            </nav>

        </aside>

        <div className="main-container">
        <div className='admin-container'>
            <div className='table-header'>
            <h3>{currentView === 'ACL' ? 'Access Control (ACL)' : currentView}</h3>
            <div className='search-container'>
    <input
      type='text'
      className='search-input'
      value={searchTerm}
      placeholder={
        currentView === 'User Management' || currentView === 'ACL'
          ? 'Search Username...'
          : `Search ${currentView}...`
      }
      onChange={(e) => handleSearch(e.target.value)}
    />

              {currentView === 'Roles' && <button className='add-role-button'onClick={handleAddRoleClick}>Add Role</button>}
              {currentView === 'Regulators' && <button className='add-role-button' onClick={handleAddRegulatorClick} disabled={usedCount >= totalCount} 
              title={usedCount >= totalCount ? "Regulator add limit exceeded" : ""}>Add Regulator</button>}            
                {currentView === 'ACL' && <button className='add-role-button' onClick={handleAddACLClick}>Add Access(ACL)</button>}
              {currentView === 'User Management' && <button className='add-role-button' onClick={handleAddUserClick}>Add User</button>}
              {currentView === 'Super Admins' && <button className='add-role-button' onClick={handleSuperAdminClick}>Add Super Admin</button>}
              {currentView === 'Generate Token' && <button className='add-role-button' onClick={handleGenerateToken}>Generate Token</button>}
            </div>
            </div>
            <hr/>
        <div className='admin-table-container'>
          {error ? (
            <div className="error-message">Data not Found</div>
          ) : AdminFormLoading ? (
            <div className="admin-loader-container">
              <div className="formloader"></div>
            </div>
          ) : (
            <>
                    {currentView === 'Generate Token' ? (
                        <div className='token-content'>
                            <h3>Generate Token</h3>
                            <p className='token'>{token}</p>
                            <div className="token-buttons">
                                <button className="copy-token-button" onClick={handleCopyToken}>
                                    Copy Token
                                </button>
                                <button className="regenerate-token-button" onClick={handleRegenerateToken}>
                                    Regenerate Token
                                </button>
                            </div>
                        </div>
                    ) : (
                      <table className="custom-table">
                      <thead className="custom-header">
                        <tr>
                          <th onClick={() => handleSort('username')}>
                            {currentView === 'ACL' || currentView === 'User Management' || currentView === 'Subscription' ? 'Username' : currentView}
                            <span className={`sort-icons ${sortConfig.key === 'username' && sortConfig.direction}`}>
                              <i className="fas fa-arrow-up"></i>
                              <i className="fas fa-arrow-down"></i>
                            </span>
                          </th>
                          {(currentView === 'ACL') && (
                          <th onClick={() => handleSort('lob')}>
                            LOB
                            <span className={`sort-icons ${sortConfig.key === 'lob' && sortConfig.direction}`}>
                              <i className="fas fa-arrow-up"></i>
                              <i className="fas fa-arrow-down"></i>
                            </span>
                          </th>
                        )}
                            {currentView === 'ACL' && (
                            <th onClick={() => handleSort('regulators')}>
                              Regulator
                              <span className={`sort-icons ${sortConfig.key === 'regulators' && sortConfig.direction}`}>
                                <i className="fas fa-arrow-up"></i>
                                <i className="fas fa-arrow-down"></i>
                              </span>
                            </th>
                          )}
                          {currentView === 'ACL' && (
                            <th onClick={() => handleSort('roles')}>
                              Roles
                              <span className={`sort-icons ${sortConfig.key === 'roles' && sortConfig.direction}`}>
                                <i className="fas fa-arrow-up"></i>
                                <i className="fas fa-arrow-down"></i>
                              </span>
                            </th>
                          )}
                          {currentView === 'Roles' && (
                            <th onClick={() => handleSort('operations')}>
                              Operations
                              <span className={`sort-icons ${sortConfig.key === 'operations' && sortConfig.direction}`}>
                                <i className="fas fa-arrow-up"></i>
                                <i className="fas fa-arrow-down"></i>
                              </span>
                            </th>
                          )}
                          {currentView === 'Regulators' && (
                            <th onClick={() => handleSort('lob')}>
                              LOB
                              <span className={`sort-icons ${sortConfig.key === 'lob' && sortConfig.direction}`}>
                                <i className="fas fa-arrow-up"></i>
                                <i className="fas fa-arrow-down"></i>
                              </span>
                            </th>
                          )}
                          {currentView === 'User Management' && (
                            <>
                              <th onClick={() => handleSort('email')}>
                                Email
                                <span className={`sort-icons ${sortConfig.key === 'email' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              <th
                                style={{ padding: '8px 10px', width: '15%' }} /* Reduced width */
                                onClick={() => handleSort('lob')}
                              >
                                LOB
                                  <span className={`sort-icons ${sortConfig.key === 'lob' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              <th onClick={() => handleSort('invitation_status')}>
                                Invitation Status
                                <span className={`sort-icons ${sortConfig.key === 'invitation_status' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              <th onClick={() => handleSort('creation_ts')}>
                                User Created On
                                <span className={`sort-icons ${sortConfig.key === 'creation_ts' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                            </>
                          )}
                          {(currentView === 'Roles' || currentView === 'Regulators') && (
                            <th onClick={() => handleSort('description')}>
                              Description
                              <span className={`sort-icons ${sortConfig.key === 'description' && sortConfig.direction}`}>
                                <i className="fas fa-arrow-up"></i>
                                <i className="fas fa-arrow-down"></i>
                              </span>
                            </th>
                          )}
                          {currentView === 'Subscription' && (
                            <>
                              {/* <th onClick={() => handleSort('username')}>
                                Username
                                <span className={`sort-icons ${sortConfig.key === 'username' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th> */}
                              <th onClick={() => handleSort('id')}>
                                Subscription Name
                                <span className={`sort-icons ${sortConfig.key === 'id' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              
                              <th onClick={() => handleSort('name')}>
                                Subscription ID
                                <span className={`sort-icons ${sortConfig.key === 'name' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              <th onClick={() => handleSort('status')}>
                                Subscription Status
                                <span className={`sort-icons ${sortConfig.key === 'status' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              <th onClick={() => handleSort('validFrom')}>
                                Valid From
                                <span className={`sort-icons ${sortConfig.key === 'validFrom' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              <th onClick={() => handleSort('validUpto')}>
                                Valid Upto
                                <span className={`sort-icons ${sortConfig.key === 'validUpto' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                               <th onClick={() => handleSort('tokenUsed')}>
                                Token Usage
                                <span className={`sort-icons ${sortConfig.key === 'tokenUsed' && sortConfig.direction}`}>
                                  <i className="fas fa-arrow-up"></i>
                                  <i className="fas fa-arrow-down"></i>
                                </span>
                              </th>
                              
                            </>
                          )}

                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>{renderTableContent()}</tbody>
                    </table>
                    
             )}
                </>
          )}
        </div>
      </div>

        </div>
      </div>
      {isAddRoleOpen && (
  <div className="add-role-modal">
    <div className="add-role-form">
      <div className="add-role-header">
        <h3>{isEditMode ? 'Edit Role' : 'Add Role'}</h3>
        <button className="close-modal" onClick={handleCloseAddRole}>×</button>
      </div>
      <label>Role:</label>
          <textarea
            className="admin-role"
        placeholder="Role Title"
            value={roleTitle}
            onChange={(e) => setRoleTitle(e.target.value)}
          />
           <label>Role Description:</label>
          <textarea
            className="admin-description"
        placeholder="Description"
            value={roleDescription}
            onChange={(e) => setRoleDescription(e.target.value)}
          />

      <div>
       
         <div>
         <label>Operations:</label>
      <MultiSelectDropdown
        optionsList={operationsList} 
        selectedOptions={selectedOperations}
        onSelectionChange={(newSelections) => handleSelectionChange(newSelections, 'operations')}
        placeholder="Select Operation..."
      />
       {/* <div className="selected-operations">
          {selectedOperations.map((operation, index) => (
            <Chip
              key={index}
              label={operation}
              onDelete={() => handleRemoveOperation(operation)} 
              variant="outlined" 
              style={{ margin: '4px' }} 
            />
          ))}
        </div> */}
    </div>
      </div>

      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddRole}>
          Cancel
        </button>
        <button
          className="admin-submit-button"
          onClick={handleAddOrEditRole}
          disabled={AdminFormLoading}
        >
          {isEditMode ? 'Edit Role' : 'Add Role'}
        </button>
      </div>
    </div>
  </div>
)}



{isAddRegulatorOpen && (
  <div className="add-regulator-modal">
    <div className="add-regulator-form">
      <div className="add-role-header">
        <h3>{isEditMode ? 'Edit Regulator' : 'Add Regulator'}</h3>
        <button className="close-modal" onClick={handleCloseAddRegulator}>×</button>
      </div>
      <label>Regulator:</label>
      <textarea
        className='admin-role'
        placeholder="Regulator Title"
        value={regulatorTitle}
        disabled={isEditMode}
        onChange={(e) => setRegulatorTitle(e.target.value)}
      />
      <label>Regulator Description:</label>
      <textarea
        className='admin-role'
        placeholder="Regulator Description"
        value={regulatorDescription}
        onChange={(e) => setRegulatorDescription(e.target.value)}
      />
    <label>LOB:</label>
      <MultiSelectDropdown
        optionsList={lobList} 
        selectedOptions={selectedLOBs}
        onSelectionChange={handleLOBSelect}
        placeholder="Select LOB..."
      />
       {/* <div className="selected-lobs">
          <label>Selected LOB:</label>
          {selectedLOBs.map((lob, index) => (
            <Chip
              key={index}
              label={lob}
              onRemove={() => handleRemoveLOB(lob)}
                />
            ))}
          </div> */}
      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddRegulator}>Cancel</button>
        <button className="admin-submit-button" onClick={handleAddOrEditRegulator}>
          {isEditMode ? 'Save Regulator' : 'Add Regulator'}
        </button>
      </div>
    </div>
  </div>
)}


{isAddACLOpen && (
        <div className="add-regulator-modal">
            <div className="add-regulator-form">
      <div className="add-role-header">
        <h3>{isEditMode ? 'Edit ACL' : 'Add ACL'}</h3>
        <button className="close-modal" onClick={handleCloseAddACL}>×</button>
      </div>
      <label>Username:</label>
      <select
        className="acl-dropdown"
        value={username}
        disabled={isEditMode}
        onChange={(e) => setUsername(e.target.value)}
      >
        <option value="">Select User</option>
        {userList.map(user => (
          <option key={user.id} value={user.id}>{user.name}</option>
        ))}
      </select>
      <label>Role:</label>
      <select
        className="acl-dropdown"
        value={role}
        onChange={(e) => setRole(e.target.value)}
      >
        <option value="">Select Role</option>
        {rolesList.filter(item => item.role !== 'Super Admin' && item.role !== 'Admin').map(roleItem => (
          <option key={roleItem.role_id} value={roleItem.role}>{roleItem.role}</option>
        ))}
      </select>
      <div>
      <label>Regulator:</label>
      <MultiSelectDropdown
        optionsList={regulatorsList} 
        selectedOptions={selectedRegulators}
        onSelectionChange={(newSelections) => handleSelectionChange(newSelections, 'regulators')}
        placeholder="Select regulator..."
      />
        {/* <div className="selected-regulators">
          <label>Selected Regulators:</label>
          {selectedRegulators.map((regulator, index) => (
            <Chip
              key={index}
              label={regulator}
              onRemove={() => handleRemoveRegulator(regulator)}
            />
          ))}
        </div> */}
      </div>

      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddACL}>Cancel</button>
        <button className="admin-submit-button" onClick={handleAddOrEditACL}>
          {isEditMode ? 'Edit ACL' : 'Add ACL'}
        </button>
      </div>
    </div>
  </div>
)}
    {isAddUserOpen && (
  <div className="add-regulator-modal">
    <div className="add-regulator-form">
      <div className="add-role-header">
        <h3>{isEditMode ? 'Edit User' : 'Add User'}</h3>
        <button className="close-modal" onClick={handleCloseAddUser}>×</button>
      </div>
      <label>Email:</label>
      <textarea 
        placeholder="Email" 
        value={email} 
        onChange={(e) => setEmail(e.target.value)} 
      />
      <div style={{ marginBottom: '20px' }}>
      <label>Select LOB:</label>
      <MultiSelectDropdown
        optionsList={lobList} 
        selectedOptions={selectedLOBs}
        onSelectionChange={handleLOBSelect}
        placeholder="Select LOB"
      />
      </div>
       <label>Role:</label>
  <select
        className="acl-dropdown"
        value={role}
        onChange={(e) => setRole(e.target.value)}
      >
        <option value="">Select Role</option>
        {rolesList.filter(item => item.role !== 'Super Admin' && item.role !== 'Admin').map(roleItem => (
          <option key={roleItem.role_id} value={roleItem.role}>{roleItem.role}</option>
        ))}
      </select>

      <div>
      <label>Regulator:</label>
  <MultiSelectDropdown
        optionsList={regulatorsList} 
          selectedOptions={selectedRegulators}
        onSelectionChange={(newSelections) => handleSelectionChange(newSelections, 'regulators')}
        placeholder="Select role..."
      />
        {/* <div className="selected-regulators">
          <label>Selected Regulators:</label>
          {selectedRegulators.map((regulator, index) => (
            <Chip
              key={index}
              label={regulator}
              onRemove={() => handleRemoveRegulator(regulator)}
            />
          ))}
        </div> */}
      </div>

      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddUser}>Cancel</button>
        <button className="admin-submit-button" onClick={handleAddOrEditUser}>
          {isEditMode ? 'Edit User' : 'Add User'}
        </button>
      </div>
    </div>
  </div>
)}
{isAddSuperAdminOpen && (
  <div className="add-regulator-modal">
    <div className="add-regulator-form">
      <div className="add-role-header">
        <h3>{isEditMode ? 'Edit Super Admin' : 'Add Super Admin'}</h3>
        <button className="close-modal" onClick={handleCloseAddSuperAdmin}>×</button>
      </div>

      {/* <textarea 
        placeholder="Email" 
        value={superAdminEmail} 
        onChange={(e) => setSuperAdminEmail(e.target.value)} 
      /> */}
       <label>Username:</label>
  <select
        className="acl-dropdown"
        value={superAdminEmail}
        onChange={(e) => setSuperAdminEmail(e.target.value)}
      >
        <option value="">Select User</option>
        {userList.map(user => (
          <option key={user.id} value={user.id}>{user.name}</option>
        ))}
      </select>

      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddSuperAdmin}>Cancel</button>
        <button className="admin-submit-button" onClick={handleAddOrEditSuperAdmin}>
          {isEditMode ? 'Edit Super Admin' : 'Add Super Admin'}
        </button>
      </div>
    </div>
  </div>
)}

{subscriptionManageOpen && selectedSubscriptionDetails && (
  <div className="add-regulator-modal">
    <div className="add-regulator-form">
      <div className="add-role-header">
        <h3>Subscription Details</h3>
        <button className="close-modal" onClick={handleCloseManageSubscription}>×</button>
      </div>

      <div className="subscription-details">
        <div className="detail-row"><span className="label">Name:</span> {selectedSubscriptionDetails.name}</div>
        <div className="detail-row"><span className="label">Email:</span> {selectedSubscriptionDetails.beneficiary?.emailId}</div>
        <div className="detail-row"><span className="label">Plan ID:</span> {selectedSubscriptionDetails.planId}</div>
        <div className="detail-row"><span className="label">Offer ID:</span> {selectedSubscriptionDetails.offerId}</div>
        <div className="detail-row"><span className="label">Publisher ID:</span> {selectedSubscriptionDetails.publisherId}</div>
        <div className="detail-row"><span className="label">Subscription Status:</span> {selectedSubscriptionDetails.saasSubscriptionStatus}</div>
        <div className="detail-row"><span className="label">Auto Renew:</span> {selectedSubscriptionDetails.autoRenew ? 'Yes' : 'No'}</div>
        <div className="detail-row"><span className="label">Start Date:</span> {new Date(selectedSubscriptionDetails.term.startDate).toLocaleDateString()}</div>
        <div className="detail-row"><span className="label">End Date:</span> {new Date(selectedSubscriptionDetails.term.endDate).toLocaleDateString()}</div>
        <div className="detail-row"><span className="label">Allowed Operations:</span> {selectedSubscriptionDetails.allowedCustomerOperations.join(', ')}</div>
        <div className="detail-row"><span className="label">Token usage:</span> {selectedSubscriptionDetails.token_usage}</div>
      </div>

      <div className="modal-footer">
        <button className="cancel-button-admin" onClick={handleCloseManageSubscription}>Close</button>
      </div>
    </div>
  </div>
)}



    </div>
    <ToastContainer position="top-center" autoClose={5000} hideProgressBar={false} newestOnTop={true} closeOnClick pauseOnHover draggable />
    </>
  );
};

export default RBACPage;
