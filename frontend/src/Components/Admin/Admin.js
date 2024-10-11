import React, { useState, useEffect } from 'react';
import './Admin.css';
import { FaEdit, FaTrash } from 'react-icons/fa';
import { ToastContainer, toast } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';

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
const [userType, setUserType] = useState('add'); // 'add' for Add User, 'invite' for Invite User
const [firstName, setFirstName] = useState('');
const [lastName, setLastName] = useState('');
const [email, setEmail] = useState('');
const [selectedUserId, setSelectedUserId] = useState(null);
const [isUserProfileDropdownOpen, setIsUserProfileDropdownOpen] = useState(false);
const [isDarkMode, setIsDarkMode] = useState(false);
const [token, setToken] = useState(null);
const [operationsList, setOperationsList] = useState([]);
const [selectedRegulators, setSelectedRegulators] = useState([]);


// useEffect(() => {

//   fetch('/users_list') 
//   .then(response => response.json())
//   .then(data => {
//     const formattedUserList = data.map((email, index) => ({
//       id: email, 
//       name: email 
//     }));
//     setUserList(formattedUserList);
//   })
//   .catch(err => console.error(err));

//   fetch('rbac/get_roles') 
//     .then(response => response.json())
//     .then(data => setRolesList(data))
//     .catch(err => console.error(err));

//   fetch('rbac/get_regulators') 
//     .then(response => response.json())
//     .then(data => setRegulatorsList(data))
//     .catch(err => console.error(err));
// }, []);

  // useEffect(() => {
  //   fetchData();
  // }, [currentView]);
  const fetchUsers = async () => {
    try {
      const response = await fetch('/users_list');
      const data = await response.json();
      const formattedUserList = data.map((email) => ({
        id: email,
        name: email,
      }));
      setUserList(formattedUserList);
    } catch (err) {
      console.error("Error fetching users:", err);
    }
  };
  
  const fetchRoles = async () => {
    try {
      const response = await fetch('rbac/get_roles');
      const data = await response.json();
      setRolesList(data);
    } catch (err) {
      console.error("Error fetching roles:", err);
    }
  };
  
  const fetchRegulators = async () => {
    try {
      const response = await fetch('rbac/get_regulators');
      const data = await response.json();
      setRegulatorsList(data);
    } catch (err) {
      console.error("Error fetching regulators:", err);
    }
  };
  const fetchOperations = async () => {
    try {
      const response = await fetch('/rbac/get_operations');
      const data = await response.json();
      setOperationsList(data);
    } catch (err) {
      console.error("Error fetching operations:", err);
    }
  };
  useEffect(() => {
    const fetchInitialData = async () => {
      await Promise.all([
        fetchUsers(), 
        fetchRoles(), 
        fetchRegulators()
      ]);
    };
  
    fetchInitialData(); // Fetch users, roles, and regulators on component mount
  
    fetchData(); // Fetch data based on currentView
  }, [currentView]);
  
  const fetchData = async () => {
    setAdminFormLoading(true);
    try {
        const endpoint = getEndpoint(currentView);
        
        // Fetch roles operations if the current view is "Roles"
        if (currentView === 'Roles') {
            await fetchOperations(); // Fetch operations specifically for the Roles view
        }

        const response = await fetch(endpoint);
        const data = await response.json();

        if (!data.length) {
            setError(true);
            return;
        }

        // Set data based on currentView
        switch (currentView) {
            case 'Roles':
                setRoles(data);
                break;
            case 'Regulators':
                setRegulators(data);
                break;
            case 'ACL':
                setAcls(data);
                break;
            case 'User Management':
                setUsers(data);
                break;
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
      case 'Roles': return 'rbac/get_roles';
      case 'Regulators': return 'rbac/get_regulators';
      case 'ACL': return 'rbac/get_acl_rules';
      case 'User Management': return '/users_details';
      default: return 'rbac/get_roles';
    }
  };
  const fetchUserList = async () => {
    try {
      const response = await fetch('/users_list');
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
    setRegulatorTitle('');
    setIsEditMode(false); 
    setRegulatorDescription('');
    setLob([]);
    setIsAddRegulatorOpen(true);
    setIsAddRoleOpen(false); 
    setIsAddACLOpen(false);
  };

  const handleAddACLClick = () => {
    setUsername('');
    setIsEditMode(false); 
    setRole('');
    setLob([]);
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

  const handleLOBSelect = (value) => {
    if (value && !selectedLOBs.includes(value)) {
      setSelectedLOBs([...selectedLOBs, value]);
    }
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
    // Add your logic for adding the user here
    // For example: createUser({ username, email, userType });
    handleCloseAddUser(); // Close modal after adding
  };
  const handleAddUserClick = () => {
    setFirstName('');
    setLastName('');
    setEmail('');
    setIsEditMode(false);
    setUserType('addUser');
    setIsAddUserOpen(true);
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

const handleCloseAddUser = () => {
    // Close logic for the add user modal/form
    setIsAddUserOpen(false);
    setFirstName('');
    setLastName('');
    setEmail('');
    setSelectedUserId(null);
    setIsEditMode(false);
};


const handleAddOrEditUser = async () => {
  // Ensure email field is filled
  if (!email) {
    toast.error("Please provide the email for the invite.");
    return;
  }

  setIsAddUserOpen(false);
  setAdminFormLoading(true);

  try {
    // Set the endpoint for editing or inviting users
    const url = isEditMode ? '/edit_user' : '/invite_user';

    // Set payload for editing or inviting user (only email is needed for invite)
    const payload = isEditMode
      ? {
          email_id: email,
          user_id: selectedUserId // Use the selected user's ID for editing
        }
      : {
          email_id: email // Only send the email for inviting a user
        };

    // POST method for both edit and invite
    const method = 'POST';

    const response = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const responseData = await response.json(); // Parse the response

    if (response.ok) {
      if (responseData.status === "existing_user") {
        // Handle case where user already exists
        toast.error("User already exists.");
      } else {
        // Reset the form and show success message
        handleCloseAddUser();
        fetchData(); // Refresh the list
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

  
  const handleDeleteRole = async (roleId) => {
    setAdminFormLoading(true)
    try {
        const response = await fetch(`/rbac/delete_role`, {
            method: 'POST', // Assuming POST is used, confirm with your API
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role_id: roleId }),
        });

        if (response.ok) {
            toast.success('Role deleted successfully!');
            fetchData(); // Refresh the roles list after deletion
        } else {
            toast.error('Role not deleted. Please try again.');
        }
    } catch (error) {
        toast.error('Role not deleted. Please try again.');
    }
    setAdminFormLoading(false)
};

const handleDeleteRegulator = async (regulatorId) => {
  setAdminFormLoading(true)
  try {
      const response = await fetch(`/rbac/delete_regulator`, {
          method: 'POST', // Assuming POST is used, confirm with your API
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ regulator_id: regulatorId }),
      });

      if (response.ok) {
          toast.success('Regulator deleted successfully!');
          fetchData(); // Refresh the roles list after deletion
      } else {
          toast.error('Regulator not deleted. Please try again.');
      }
  } catch (error) {
      toast.error('Regulator not deleted. Please try again.');
  }
  setAdminFormLoading(false)
};
const handleDeleteAcl = async (aclId) => {
  setAdminFormLoading(true)
  try {
      const response = await fetch(`/rbac/delete_acl_rule`, {
          method: 'POST', // Assuming POST is used, confirm with your API
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ acl_id: aclId }),
      });

      if (response.ok) {
          toast.success('ACL deleted successfully!');
          fetchData(); // Refresh the roles list after deletion
      } else {
          toast.error('ACL not deleted. Please try again.');
      }
  } catch (error) {
      toast.error('ACL not deleted. Please try again.');
  }
  setAdminFormLoading(false)
};

const handleDeleteUser = async (userId) => {
  setAdminFormLoading(true)
  try {
      const response = await fetch(`/delete_user`, {
          method: 'POST', // Assuming POST is used, confirm with your API
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: userId }),
      });

      if (response.ok) {
          toast.success('User deleted successfully!');
          fetchData(); // Refresh the roles list after deletion
      } else {
          toast.error('User not deleted. Please try again.');
      }
  } catch (error) {
      toast.error('User not deleted. Please try again.');
  }
  setAdminFormLoading(false)
};
const handleAddOrEditRole = async () => {
  if (!roleTitle || !roleDescription || selectedOperations.length === 0) {
    toast.error("Please fill all fields and select at least one operation.");
    return;
  }

  // Update: Formatting selected operations with quotes and commas
  const formattedOperations = selectedOperations.join(',');

  const payload = {
    role: roleTitle,                    
    description: roleDescription,        
    operations: formattedOperations  // Comma-separated and quoted operations
  };

  setIsAddRoleOpen(false);
  setAdminFormLoading(true);

  try {
    const url = isEditMode
      ? `/rbac/edit_role`   
      : `/rbac/add_role`;  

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
      // Reset form fields
      setRoleTitle('');
      setRoleDescription('');
      setSelectedOperations([]);
      setIsEditMode(false);
      fetchData();
      toast.success(isEditMode ? 'Role edited successfully!' : 'Role added successfully!');
    } else {
      throw new Error();
    }
  } catch (error) {
    toast.error(isEditMode ? 'Role not edited. Please try again.' : 'Role not added. Please try again.');
  } finally {
    setAdminFormLoading(false);  // Hide loading indicator
  }
};

  const handleAddOrEditRegulator = async () => {
    if (!regulatorTitle || !regulatorDescription || !lob) {
      toast.error("Please fill all fields.");
      return;
    }
  
    // Convert the selectedLOBs array to a comma-separated string
    const lobString = selectedLOBs.join(',');
  
    const payload = {
      regulator: regulatorTitle,                    
      LOB: lobString,   // Sending LOB as a comma-separated string
      description: regulatorDescription,
    };
  
    setIsAddRegulatorOpen(false);
    setAdminFormLoading(true);
    console.log(isEditMode);
    try {
      const url = isEditMode ? '/rbac/edit_regulator' : '/rbac/add_regulator';
      const method = isEditMode ? 'POST' : 'POST'; 
      const editPayload = isEditMode
        ? { ...payload, regulator_id: selectedRegulator.regulator_id } 
        : payload;
  
      console.log('Payload:', editPayload); 
      console.log('URL:', url); 
  
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editPayload),
      });
  
      const responseData = await response.json();
      console.log('Response Data:', responseData); 
  
      if (response.ok) {
        setRegulatorTitle('');
        setRegulatorDescription('');
        setLob('');
        setIsAddRegulatorOpen(false);
        setIsEditMode(false);
        fetchData(); 
        toast.success(isEditMode ? 'Regulator edited successfully!' : 'Regulator added successfully!');
      } else {
        setRegulatorTitle('');
        setRegulatorDescription('');
        setLob('');
        setIsAddRegulatorOpen(false);
        setIsEditMode(false);
        fetchData();
        toast.error(isEditMode ? 'Regulator not edited. Please try again.' : 'Regulator not added. Please try again.');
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
        ? '/rbac/edit_acl_rule'
        : '/rbac/add_acl_rule';
  
      const method = isEditMode ? 'POST' : 'POST';
      const editPayload = isEditMode
        ? { ...payload, acl_id: selectedACL.acl_id }
        : payload;
  
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editPayload),
      });
  
      if (response.ok) {
        setUsername('');
        setRole('');
        setSelectedRegulators([]); // Reset regulators selection
        setIsAddACLOpen(false);
        setIsEditMode(false);
        fetchData(); // Fetch updated ACLs after addition/edit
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

  const handleOpenAddACL = () => {
    setUsername('');
    setRole('');
    setRegulator('');
    setIsEditMode(false);
    setIsAddACLOpen(true);
  };
  const handleGenerateToken = () => {
    setAdminFormLoading(true); // Set loading state
    fetch('/generate_token', {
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
        setToken(token); // Update the token state
        setError(null); // Clear any previous errors
      })
      .catch(error => {
        console.error('Failed to generate token:', error);
        setError('Failed to generate token. Please try again.'); // Update error state
      })
      .finally(() => {
        setAdminFormLoading(false); // Reset loading state
      });
  };
  const handleEditAcl = (acl) => {
    setSelectedACL(acl);
  setUsername(acl.username); 
  setRole(acl.role[0] || ""); 
  setSelectedRegulators(acl.regulator || []); // Ensure all regulators are set correctly
  setIsEditMode(true);
  setIsAddACLOpen(true);
};
const toggleUserProfileDropdown = () => {
  setIsUserProfileDropdownOpen(!isUserProfileDropdownOpen);
};
const handleUserOptionClick = async (option) => {
  switch (option) {
    case 'Logout':
      try {
        // Fetch the authentication type
        const authTypeResponse = await fetch('/logout_type', {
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
          logoutUrl = '/microsoft/logout';
        } else if (authType === 'Google') {
          logoutUrl = '/google/logout';
        } else {
          throw new Error('Unknown authentication type');
        }

        const response = await fetch(logoutUrl, {
          method: 'GET',
          credentials: 'include',
        });
        if (response.ok) {
          window.location.href = '/';
        } else {
          console.error('Logout failed:', response);
        }
      } catch (error) {
        console.error('There was an error logging out', error);
      }
      break;
   
    case 'Prompt':
      window.location.href = '/chat';
      break;
    
    case 'Admin':
      window.location.href = '/admin';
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
  fetch('/generate_token', {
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
      setToken(newToken); // Assuming you have a state variable for the token
    })
    .catch(error => {
      console.error('Failed to regenerate token:', error);
    });
};

  const renderTableContent = () => {
    if (currentView === 'Roles') {
      return roles.map((role, index) => (
        <tr key={index}>
          <td>{role.role}</td>
          <td>
            <div className="chips-container">
              {role.operations?.map((operation, opIndex) => {
                const isEven = opIndex % 2 === 0;
                const chipClass = isEven ? 'read-chip' : 'write-chip'; 
  
                return (
                  <span key={opIndex} className={`chip ${chipClass}`}>
                    {operation === '*' ? 'Full Access' : operation}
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
                  setSelectedOperations(role.operations);
                  setIsAddRoleOpen(true);
                  setIsEditMode(true);
                }}
                // disabled={true}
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
      return regulators.map((regulator, index) => (
        <tr key={index}>
          <td>{regulator.regulator}</td>
          <td>
            <div className="chips-container">
              {regulator.lob?.split(',').map((lob, i) => (
                <span key={i} className="chip lob-chip">{lob.trim()}</span> 
              ))}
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
                  setLob(regulator.lob);
                  setRegulatorDescription(regulator.description);
                  setIsAddRegulatorOpen(true);
                  setIsEditMode(true);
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
    
  
    // if (currentView === 'Regulators') {
    //   return regulators.map((regulator, index) => (
    //     <tr key={index}>
    //       <td>{regulator.regulator}</td>
    //       <td>{regulator.lob}</td>
    //       <td>{regulator.description}</td>
    //       <td>
    //       <div className="action-buttons">
    //         <button className="edit-button"
    //         onClick={() => {
    //           setSelectedRegulator(regulator);
    //             setRegulatorTitle(regulator.regulator); 
    //             setLob(regulator.lob); 
    //             setRegulatorDescription(regulator.description); 
    //             setIsAddRegulatorOpen(true);  
    //             setIsEditMode(true);      
    //         }}>
    //          <img
    //           src="/edit.png" 
    //           alt="Edit"
    //           className="action-icon"
    //         />
    //           </button>
    //         <button className="delete-button"
    //         onClick={() => handleDeleteRegulator(regulator.regulator_id)}>
    //         <img
    //           src="/delete.png" 
    //           alt="delete"
    //           className="action-icon"
    //         />
    //           </button>
    //           </div>
    //       </td>
    //     </tr>
    //   ));
    // }

    if (currentView === 'ACL') {
      return acls.map((acl, index) => (
        <tr key={index}>
          <td>{acl.username}</td>
          <td>
            <div className="chips-container">
              {acl.regulator.map((regulator, i) => (
                <span key={i} className="chip lob-chip">
                  {regulator}
                </span>
              ))}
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
        return users.map((user, index) => {
          const fullName = `${user.firstname || ''} ${user.lastname || ''}`.trim() || 'Unknown Name';
          return (
            <tr key={index}>
              <td>{fullName}</td>
              <td>{user.user_name}</td>
              <td>{user.invitation_status}</td>
              <td>{user.creation_ts}</td>
              <td>
              <div className="action-buttons">
                <button className="edit-button"
                 onClick={() => handleEditUser(user)}
                 disabled={true}>
                <img
                    src="/edit.png" 
                    alt="Edit"
                    className="action-icon"
                    />
                </button>
                <button className="delete-button"
                onClick={() => handleDeleteUser(user.user_id)}>
                <img
                    src="/delete.png" 
                    alt="delete"
                    className="action-icon"
                    />
                </button>
                </div>
              </td>
            </tr>
          );
        });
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
        <div className="user-profile-container">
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
            {/* <button
                className={`sidebar-button ${currentView === 'Super Admin' ? 'active' : ''}`}
                onClick={() => setCurrentView('Super Admin')}
            >
                Super Admin
            </button> */}
            {/* <button
                className={`sidebar-button ${currentView === 'Generate Token' ? 'active' : ''}`}
                onClick={() => setCurrentView('Generate Token')}
            >
                Generate Token
            </button> */}
            </nav>

        </aside>

        <div className="main-container">
        <div className='admin-container'>
            <div className='table-header'>
            <h3>{currentView === 'ACL' ? 'Access Control (ACL)' : currentView}</h3>
              {currentView === 'Roles' && <button className='add-role-button'onClick={handleAddRoleClick}>Add Role</button>}
              {currentView === 'Regulators' && <button className='add-role-button' onClick={handleAddRegulatorClick}>Add Regulator</button>}
              {currentView === 'ACL' && <button className='add-role-button' onClick={handleAddACLClick}>Add Access(ACL)</button>}
              {currentView === 'User Management' && <button className='add-role-button' onClick={handleAddUserClick}>Add User</button>}
              {currentView === 'Super Admin' && <button className='add-role-button' onClick={handleAddACLClick}>Add Super Admin</button>}
              {currentView === 'Generate Token' && <button className='add-role-button' onClick={handleGenerateToken}>Generate Token</button>}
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
                            <p>{token}</p>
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
            <table className='custom-table'>
              <thead className='custom-header'>
                <tr>
                  <th>
                    {currentView === 'ACL' || currentView === 'User Management' ? 'Username' : currentView}
                  </th>
                  {currentView === 'Roles' && <th>Operations</th>}
                  {currentView === 'Regulators' && <th>LOB</th>}
                  {currentView === 'ACL' && <th>Regulators</th>}
                  {currentView === 'ACL' && <th>Roles</th>}
                  {currentView === 'User Management' && <th>Email</th>}
                  {currentView === 'User Management' && <th>Invitation Status</th>}
                  {currentView === 'User Management' && <th>User Created On</th>}
                  {(currentView === 'Roles' || currentView === 'Regulators') && <th>Description</th>} 
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {renderTableContent()}
              </tbody>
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
      
      {/* Role Title with floating label */}
      <div className={`floating-label-container ${roleTitle ? 'has-value' : ''}`}>
        <label className="floating-label">
          <span className="floating-label-text">Role Title</span>
          <textarea
            className="admin-role"
            value={roleTitle}
            onChange={(e) => setRoleTitle(e.target.value)}
          />
        </label>
      </div>

      {/* Description with floating label */}
      <div className={`floating-label-container ${roleDescription ? 'has-value' : ''}`}>
        <label className="floating-label">
          <span className="floating-label-text">Description</span>
          <textarea
            className="admin-description"
            value={roleDescription}
            onChange={(e) => setRoleDescription(e.target.value)}
          />
        </label>
      </div>

      {/* Operations Dropdown */}
      <div className={`floating-label-container ${selectedOperations.length > 0 ? 'has-value' : ''}`}>
        <label className="floating-label">
          <span className="floating-label-text">Select Operation</span>
          <select
            id="operations-select"
            onChange={(e) => handleOperationsSelect(e.target.value)}
          >
            <option value="">-- Select Operation --</option>
            {operationsList.map((operation, index) => (
              <option key={index} value={operation}>{operation}</option>
            ))}
          </select>
        </label>
      </div>

      <div className="selected-operations">
        <label>Selected Operation:</label>
        {selectedOperations.map((operation, index) => (
          <Chip
            key={index}
            label={operation}
            onRemove={() => handleRemoveOperation(operation)}
          />
        ))}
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
      <textarea
        className='admin-role'
        placeholder="Regulator Title"
        value={regulatorTitle}
        onChange={(e) => setRegulatorTitle(e.target.value)}
      />
      <textarea
        className='admin-role'
        placeholder="Regulator Description"
        value={regulatorDescription}
        onChange={(e) => setRegulatorDescription(e.target.value)}
      />
       <div>
       <select id="lob-select" onChange={(e) => handleLOBSelect(e.target.value)}>
          <option value="">-- Select LOB --</option>
          <option value="LOB1">LOB1</option>
          <option value="LOB2">LOB2</option>
          <option value="LOB3">LOB3</option>
        </select>
        <div className="selected-lobs">
        <div className="selected-lobs">
          <label>Selected LOB:</label>
          {selectedLOBs.map((lob, index) => (
            <Chip
              key={index}
              label={lob}
              onRemove={() => handleRemoveLOB(lob)}
                />
            ))}
          </div>
        </div>
      </div>
      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddRegulator}>Cancel</button>
        <button className="admin-submit-button" onClick={handleAddOrEditRegulator}>
          {isEditMode ? 'Edit Regulator' : 'Add Regulator'}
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

      <select
        className="acl-dropdown"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
      >
        <option value="">Select User</option>
        {userList.map(user => (
          <option key={user.id} value={user.id}>{user.name}</option>
        ))}
      </select>

      <select
        className="acl-dropdown"
        value={role}
        onChange={(e) => setRole(e.target.value)}
      >
        <option value="">Select Role</option>
        {rolesList.map(roleItem => (
          <option key={roleItem.role_id} value={roleItem.role}>{roleItem.role}</option>
        ))}
      </select>

      <div>
        <select
          className="acl-dropdown"
          value={regulator} 
          onChange={(e) => handleRegulatorSelect(e.target.value)}
        >
          <option value="">Select Regulator</option>
          {regulatorsList
    .filter(item => item.regulator !== 'Super Admin' && item.regulator !== 'Admin')  // Exclude 'Super Admin' and 'Admin'
    .map(regulatorItem => (
      <option key={regulatorItem.regulator_id} value={regulatorItem.regulator}>
        {regulatorItem.regulator}
      </option>
    ))}
        </select>

        <div className="selected-regulators">
          <label>Selected Regulators:</label>
          {selectedRegulators.map((regulator, index) => (
            <Chip
              key={index}
              label={regulator}
              onRemove={() => handleRemoveRegulator(regulator)}
            />
          ))}
        </div>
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
        <h3>{isEditMode ? 'Edit User' : 'Invite User'}</h3>
        <button className="close-modal" onClick={handleCloseAddUser}>×</button>
      </div>

      {/* Always show the email field for inviting a user */}
      <textarea 
        placeholder="Email" 
        value={email} 
        onChange={(e) => setEmail(e.target.value)} 
      />

      <div className="modal-footer">
        <button className="cancel-button" onClick={handleCloseAddUser}>Cancel</button>
        <button className="admin-submit-button" onClick={handleAddOrEditUser}>
          {isEditMode ? 'Edit User' : 'Invite User'}
        </button>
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
