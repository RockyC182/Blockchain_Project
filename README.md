# Project Code Explanation

This report will explain the code in the frontend and the contract.

## 1. Contract

This inheritance contract holds the ETH of each owner, and their beneficiaries can claim their own share when the owner isn't active anymore. The contract uses `ReentrancyGuard` from OpenZeppelin and can be used as owner and small group of beneficiaries (up to 20), and some readable only functions that can be called through frontend.

Each owner can own exactly one plan, stored in `mapping (address => Plan) public plans`. Each plan can store:

* At most **20 beneficiaries**, each with total shares up to **10000**
* The **deposited balance**
* The **owner's last check-in time**
* An **inactivity period** between **1 and 365 days** *(In the video, we will shorten the inactivity period into around 1 minute for demonstration)*

`updateInactivityPeriod()`, `deposit()`, `withdraw()`, and `confirm()` functions will refresh the `lastCheckIn`. The whole process can be described as **active**, **expired**, **activated**, **claimed**, with **cancelled** available to the owner before the first claim.

### Functions of this Contract

Listed according to their functionality:

* **Updating plan:** `createPlan()`, `updateBeneficiaries()`, `updateInactivityPeriod()`, `cancelPlan()`
* **Balance-related:** `deposit()`, `withdraw()`
* **Check in:** `confirm()`
* **Inheritance activated:** `activateInheritance()`, `claim()`
* **View:** `isClaimable()`, `getClaimStatus()`, `getPlanSummary()`, `getBeneficiary()`, `requestorInfo()`, `getBeneficiaryCount()`, `hasPlan()`

### Security & Constraints

* **Reentrancy Protection:** All ETH-transferring functions (`withdraw()`, `claim()`, `cancelPlan()`) are protected by `ReentrancyGuard`, preventing any malicious action that wants to be re-entering the function.
* **Error Handling:** When creating the plan, we catch all of the errors, including repeated beneficiaries, zero address, `owner = beneficiary`, and `0` share beneficiary.
* **Gas & Overflow Prevention:** The maximum beneficiaries and inactivity period constraints prevent exceeding gas fee and timestamp overflow.
* **Permissionless Activation:** Activation of each plan is permissionless; once the deadline is passed, the beneficiaries can automatically claim their own shares.

---

## 2. Frontend

The frontend consists of an **index page**, a **“register” page** allowing anyone to create their plan, and **two individual pages** for owner and beneficiary. The coding process is done in TypeScript, which is then compiled into JavaScript for browser. The codes are assumed to be open-sourced, allowing anyone who wants to utilise this contract to download, thus releasing any safety concern. Although anyone can use the contract directly without the frontend, the frontend provides a more convenient way.

### Connecting to the Contract

To connect the frontend to the contract, we imported module `ethers` and followed the process:

1. Ask user to connect to MetaMask and get a `Signer` object from MetaMask. `Signer` is a communicator between our frontend and the wallet.
2. Wrap our contract in `Contract` class, by specifying the contract address, the contract ABI, and the signer. This allows us to directly call functions in the contract in a way like how we call a method in a class.

### Input Validation

To prevent users from sending invalid transactions, which cause revert and waste their money, we validate inputs before submitting the transaction to MetaMask. MetaMask would also validate the transaction itself, but checking one more time in our frontend is more secure and is necessary for the two transactions when creating a plan. Any invalid inputs or errors encountered would be turned into a description on the page.

### Opening the frontend

The website cannot be simply opened by clicking the html because MetaMask dont actually work for local files. Hence, to connect the wallet:

1) Download Live Server extension from Ritwick Dey in VS Code

2) In VS Code, open index.html with Live Server (right-click)
For Mac: Do not use Safari. If the default browser is Safari, copy the link to Google

3) Open MetaMask from Google extension and unlock

4) Click connect wallet from the website

5) In the side screen of MetaMask, click Connect

### AI
Ai-generated codes have been implemented in the frontend. They have been read, understood and verified.