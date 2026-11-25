// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

contract InheritanceSystem is ReentrancyGuard {

    uint public constant MAX_BENEFICIARIES = 20; //expand array too expensive, we need a limit
    uint public constant TOTAL_SHARES = 10000;
    uint public constant MAX_INACTIVITY = 365 days;

    struct beneficiary {
        address payable wallet;
        uint share;
        bool claimed;
    }

    struct Plan { //implement by the owner
        beneficiary[] beneficiaries;

        uint balance;
        uint lastCheckIn;
        uint inactivityPeriod;

        uint claimableBalance; //decrease when someone claimed
        uint totalClaimed; //max should be balance
        uint claimedCount; //max should be no. of beneficiaries

        bool inheritanceActivated; //true when the owner is inactive
        bool exists;
    }

    mapping(address => Plan) public plans;
    //this contract can be used by mulitple owners, so we use mapping to store different plans


    //Events to be broadcasted
    //use indexed for specific person
    event PlanCreated (address indexed owner, uint beneCount);
    event Deposited (address indexed owner, uint amount);
    event Confirmed (address indexed owner, uint timestamp);
    event Claimed (address indexed owner, address indexed beneficiary, uint amount);
    event Withdrawn (address indexed owner, uint amount);
    event BeneficiariesUpdated (address indexed owner, uint beneficiaryCount);
    event InactivityPeriodUpdated (address indexed owner, uint oldPeriod, uint newPeriod);
    event InheritanceActivated (address indexed owner, uint claimableBalance, uint timestamp);
    event PlanCancelled (address indexed owner);

    modifier planExisted (address owner) {
        require (plans[owner].exists, "Error: Not such plan exists");
        _;
    } //prevent using function without creating plan

    modifier planDoesNotExisted (address owner) {
        require (!plans[owner].exists, "Error: plan already existed, you cannot create a new one");
        _;
    } //each owner only can have one plan

    modifier inheritanceNotActivated (address owner) {
        require (!plans[owner].inheritanceActivated, "You cannot change it after inheritance activated!");
        _;
    } //some functions only can be used before ddl


    function createPlan (address[] calldata beneWallets, uint[] calldata beneShares, uint inactivityPeriod) external planDoesNotExisted(msg.sender) {
        require (beneWallets.length > 0, "At least one beneficiary");
        require (beneWallets.length == beneShares.length, "Array mismatched");
        require (inactivityPeriod >= 1 days, "Inactivity period too short!");
        require (beneWallets.length <= MAX_BENEFICIARIES, "Too many beneficiaries!");
        require (inactivityPeriod <= MAX_INACTIVITY, "The inactivity period too long!");

        uint beneSharesSum = 0;
        for (uint i = 0; i < beneWallets.length; i++) {
            for (uint j = 0; j < i; j++) {
                require (beneWallets[i] != beneWallets[j], "Repeated beneficiary!");
            }
            require (beneWallets[i] != address(0), "Beneficiary cannot be zero address!");
            require (beneWallets[i] != msg.sender, "Owner cannot be their own beneficiary!");
            require (beneShares[i] > 0, "Beneficiary share cannot be zero");
            beneSharesSum += beneShares[i];
        }
        require (beneSharesSum == 10000, "Shares must equal exactly 10000 (100%)");
        //end of error handling

        Plan storage plan = plans[msg.sender];
        plan.balance = 0; //we add balance at deposit function
        plan.claimableBalance = 0;
        plan.totalClaimed = 0;
        plan.claimedCount = 0;
        plan.inactivityPeriod = inactivityPeriod;
        plan.exists = true;
        plan.inheritanceActivated = false;

        for (uint i = 0; i < beneWallets.length; i++) {
            plan.beneficiaries.push(beneficiary ({
                wallet: payable(beneWallets[i]),
                share: beneShares[i],
                claimed: false
            }));
        }

        plan.lastCheckIn = block.timestamp;

        emit PlanCreated(msg.sender, beneWallets.length);
    }
    

    function updateBeneficiaries (address[] calldata beneWallets, uint[] calldata beneShares) 
    external planExisted(msg.sender) inheritanceNotActivated(msg.sender) {
        require (beneWallets.length > 0, "At least one beneficiary");
        require (beneWallets.length == beneShares.length, "Array mismatched");
        require (beneWallets.length <= MAX_BENEFICIARIES, "Too many beneficiaries!");

        uint beneSharesSum = 0;
        for (uint i = 0; i < beneWallets.length; i++) {
            for (uint j = 0; j < i; j++) {
                require (beneWallets[i] != beneWallets[j], "Repeated beneficiary!");
            }
            require (beneWallets[i] != address(0), "Beneficiary cannot be zero address!");
            require (beneWallets[i] != msg.sender, "Owner cannot be their own beneficiary!");
            require (beneShares[i] > 0, "Beneficiary share cannot be zero");
            beneSharesSum += beneShares[i];
        }
        require (beneSharesSum == 10000, "Shares must equal exactly 10000 (100%)");
        //we verified the new array by the same error handling method

        Plan storage plan = plans[msg.sender];
        delete plan.beneficiaries; //remove the old array

        for (uint i = 0; i < beneWallets.length; i++) {
            plan.beneficiaries.push(beneficiary ({
                wallet: payable(beneWallets[i]),
                share: beneShares[i],
                claimed: false
            }));
        }

        emit BeneficiariesUpdated(msg.sender, beneWallets.length);
    }


    function updateInactivityPeriod (uint newInactivityPeriod) 
    external planExisted(msg.sender) inheritanceNotActivated(msg.sender) {
        require (newInactivityPeriod >= 1 days, "New inactivity period too short!");
        require (newInactivityPeriod <= MAX_INACTIVITY, "New inactivity period too long!");

        Plan storage plan = plans[msg.sender];
        uint oldInactivityPeriod = plan.inactivityPeriod;
        plan.inactivityPeriod = newInactivityPeriod;

        plan.lastCheckIn = block.timestamp;

        emit InactivityPeriodUpdated(msg.sender, oldInactivityPeriod, plan.inactivityPeriod);
    }


    function cancelPlan() external nonReentrant planExisted(msg.sender) {
        Plan storage plan = plans[msg.sender];
        require (!plan.inheritanceActivated || plan.claimedCount == 0, "Claims already started");
        //The owner can cancel plan if no beneficiary claim their amount 

        uint refund = plan.balance;
        delete plans[msg.sender];

        if (refund > 0) {
            (bool success, ) = payable(msg.sender).call{value: refund}("");
            require(success, "Refund failed");
        }

        emit PlanCancelled(msg.sender);
    } 
    // end of updating plan functions


    function deposit () external payable planExisted(msg.sender) inheritanceNotActivated(msg.sender) {
        Plan storage plan = plans[msg.sender];

        require (msg.value > 0, "Deposit must greater than 0");
        plan.balance += msg.value;
        plan.lastCheckIn = block.timestamp;

        emit Deposited(msg.sender, msg.value);
    }


    function withdraw (uint amount) external nonReentrant
    planExisted (msg.sender) inheritanceNotActivated (msg.sender) {
        Plan storage plan = plans[msg.sender];

        require (amount > 0, "Withdraw value must greater than 0");
        require (amount <= plan.balance, "Your withdraw exceeds claimable balance!");

        uint withdrawAmount = amount;
        plan.balance -= withdrawAmount;
        plan.lastCheckIn = block.timestamp;

        (bool success, ) = payable(msg.sender).call{value: amount}("");
        require(success, "ETH transfer failed");

        emit Withdrawn(msg.sender, withdrawAmount);
    }
    //end of balance related functions


    function confirm () external planExisted(msg.sender) 
    inheritanceNotActivated (msg.sender) {
        Plan storage plan = plans[msg.sender];

        plan.lastCheckIn = block.timestamp;

        emit Confirmed(msg.sender, block.timestamp);
    }
    //end of check in function


    function activateInheritance (address owner) public planExisted (owner) {
        Plan storage plan = plans[owner];

        require (plan.balance > 0, "Nothing to inherit!");
        require (block.timestamp >= plan.lastCheckIn + plan.inactivityPeriod, "Inactivity period haven't passed!");
        require (!plan.inheritanceActivated, "Inheritance already activiated!");

        plan.claimableBalance = plan.balance;
        plan.inheritanceActivated = true;

        emit InheritanceActivated(owner, plan.claimableBalance, block.timestamp);
    }


    function claim (address owner) external planExisted(owner) nonReentrant {
        Plan storage plan = plans[owner];

        require (plan.claimedCount < plan.beneficiaries.length, "All beneficiaries already claimed their own balance!");
        require (plan.inheritanceActivated, "Inheritance still not activiated!");

        uint callerShare = 0;
        for (uint i = 0; i < plan.beneficiaries.length; i++) {

            if (plan.beneficiaries[i].wallet == msg.sender && !plan.beneficiaries[i].claimed) {
                callerShare = plan.beneficiaries[i].share;
                plan.beneficiaries[i].claimed = true;
                break;
            }
        }

        require (callerShare > 0, "You are not beneficiary or you have already claimed");

        uint amount = (plan.claimableBalance * callerShare) / TOTAL_SHARES;

        if (plan.claimedCount + 1 == plan.beneficiaries.length) {
            amount = plan.claimableBalance - plan.totalClaimed;
        } //all decimal gives to the last claimer

        plan.balance -= amount;
        plan.totalClaimed += amount;
        plan.claimedCount++;

        (bool success, ) = payable(msg.sender).call{value: amount}("");
        require(success, "ETH transfer failed");

        emit Claimed(owner, msg.sender, amount);
    }
    //end of inheritance activated functions


    function isClaimable (address owner) external view planExisted(owner) returns (bool) {
        Plan storage plan = plans[owner];

        return block.timestamp >= plan.lastCheckIn + plan.inactivityPeriod;
    } //return to frontend, decide the claim button is light or not

    

    function getClaimStatus (address owner) external view planExisted (owner)
    returns (bool claimed, bool activated, uint deadline, uint remainingTime) {
        Plan storage plan = plans[owner];
        deadline = plan.lastCheckIn + plan.inactivityPeriod;

        for (uint i = 0; i < plan.beneficiaries.length; i++) {
            if (msg.sender == plan.beneficiaries[i].wallet) {
                if (block.timestamp >= deadline) {
                    remainingTime = 0;
                } else {
                    remainingTime = deadline - block.timestamp;
                }
                return (plan.beneficiaries[i].claimed, plan.inheritanceActivated, deadline, remainingTime);
            }
        }

        return (false, false, 0, 0);
    } //this function is for beneficiary only


    function getPlanSummary (address owner) external view planExisted (owner) 
    returns (uint balance, uint lastCheckIn, uint inactivityPeriod, 
    uint deadline, uint beneficiaryCount, uint claimableBalance,
    uint totalClaimed, bool inheritanceActivated) {
        Plan storage plan = plans[owner];

        return (plan.balance, plan.lastCheckIn, plan.inactivityPeriod,
        plan.lastCheckIn + plan.inactivityPeriod, plan.beneficiaries.length,
        plan.claimableBalance, plan.totalClaimed, plan.inheritanceActivated);
    }


    //beneficiary can get their information by using their own index
    function getBeneficiary (address owner, uint index) external view 
    planExisted (owner) returns (address wallet, uint share, bool claimed) {
        Plan storage plan = plans[owner];

        return (plan.beneficiaries[index].wallet, plan.beneficiaries[index].share,
        plan.beneficiaries[index].claimed);
    }


    function requesterInfo (address owner, address requesterWallet) external view 
    planExisted (owner) returns (bool isBeneficiary, uint share, bool claimed, uint amount) {
        Plan storage plan = plans[owner];

        uint beneAmount;
        for (uint i = 0; i < plan.beneficiaries.length; i++) {
            if (requesterWallet == plan.beneficiaries[i].wallet) {
                if (plan.inheritanceActivated) {
                    beneAmount = (plan.claimableBalance * plan.beneficiaries[i].share) / 10000;
                } else {
                    beneAmount = (plan.balance * plan.beneficiaries[i].share) / 10000;
                }
                return (true, plan.beneficiaries[i].share, plan.beneficiaries[i].claimed,
                beneAmount);
            }
        }
        return (false, 0, false, 0);
    }


    function getBeneficiaryCount (address owner) external view planExisted (owner) returns (uint count) {
        Plan storage plan = plans[owner];
        return plan.beneficiaries.length;
    }


    function hasPlan (address owner) external view returns (bool) {
        return plans[owner].exists;
    }
    //end of view functions
}
