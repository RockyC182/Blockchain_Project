// ====================
// Import and reference
// ====================
import { formatEther, isAddress } from "ethers";
import { connectWallet, describeError, timePointToString, durationToString } from "./shared.js";
// ====================
// Global Variables
// ====================
let connectedAccount = null;
let contract = null;
// ====================
// HTML Elements
// ====================
// wallet section
const walletStatus = document.querySelector("#walletStatus");
const connectButton = document.querySelector("#connectButton");
// plan lookup section
const ownerAddressInput = document.querySelector("#ownerAddressInput");
const loadButton = document.querySelector("#loadButton");
const planInfo = document.querySelector("#planInfo");
// action section
const actionArea = document.querySelector("#actionArea");
const activateButton = document.querySelector("#activateButton");
const claimButton = document.querySelector("#claimButton");
/**
 * @param enabled true means buttons are enabled. False means buttons are disabled
 */
function setActionButtonsEnabled(enabled) {
    loadButton.disabled = !enabled;
    activateButton.disabled = !enabled;
    claimButton.disabled = !enabled;
}
// ====================
// Reading the plan
// ====================
/**
 * Reads the plan of the address input by user and shows it.
 *
 * Three view functions are used:
 *   1. hasPlan(owner): does the plan exist at all?
 *   2. getPlanSummary(owner): all information about the plan
 *   3. requesterInfo(owner, myAddress): connection between me and the plan
 *
 * @returns true if the connected account is a beneficiary of that plan
 */
async function loadPlan() {
    const activeContract = contract;
    const me = connectedAccount;
    if (!activeContract || !me) {
        planInfo.innerHTML = "Please connect your wallet first.";
        return false;
    }
    const owner = ownerAddressInput.value.trim();
    if (!isAddress(owner)) {
        planInfo.innerHTML = "Please enter a valid owner address (0x...).";
        return false;
    }
    setActionButtonsEnabled(false);
    try {
        const exists = await activeContract.hasPlan(owner);
        if (!exists) {
            planInfo.innerHTML = "This address does not have an inheritance plan.";
            return false;
        }
        const [summary, myInfo] = await Promise.all([
            activeContract.getPlanSummary(owner),
            activeContract.requesterInfo(owner, me)
        ]);
        const balance = summary[0]; // wei
        const lastCheckIn = summary[1]; // timestamp
        const inactivityPeriod = summary[2]; // seconds
        const deadline = summary[3]; // timestamp
        const activated = summary[7];
        const isBeneficiary = myInfo[0];
        const myShare = myInfo[1]; // share point, eg myShare = 100 -> share% = 1%
        const iClaimed = myInfo[2];
        const myAmount = myInfo[3]; // wei
        const nowSeconds = Math.floor(Date.now() / 1000);
        const secondsLeft = Number(deadline) - nowSeconds;
        const deadlinePassed = (secondsLeft <= 0);
        let html = `
            Owner: ${owner}<br>
            Deposit in the plan: ${formatEther(balance)} ETH<br>
            Last check-in: ${timePointToString(Number(lastCheckIn))}<br>
            Inactivity period: ${durationToString(Number(inactivityPeriod))}<br>
            Deadline: ${timePointToString(Number(deadline))}<br>
            Beneficiaries: ${summary[4]}<br>
        `;
        if (activated)
            html += `Status: inheritance activated (the owner is considered inactive)<br>`;
        else if (deadlinePassed)
            html += `Status: the deadline has passed — the inheritance can be activated now<br>`;
        else
            html += `Status: waiting. ${durationToString(secondsLeft)} left before it can be activated<br>`;
        if (isBeneficiary) {
            html += `<br>
                You are a beneficiary of this plan.<br>
                Your share: ${Number(myShare) / 100}%<br>
                Your amount: ${formatEther(myAmount)} ETH<br>
                Already claimed: ${iClaimed ? "yes" : "no"}<br>`; // if (isClaimed) then "yes" else "no"
        }
        else {
            html += `<br>You are <b>not</b> a beneficiary of this plan.<br>`; //<b></b> make it bold
        }
        planInfo.innerHTML = html;
        // make activate/claim buttons enable/disable; 
        // it is more convenient to control it here rather than sending request to contract and see whether can do or not
        activateButton.disabled = !(deadlinePassed && !activated && balance > 0n); // if pass dl & not yet activated & hv $ inside, can activate
        claimButton.disabled = !(activated && isBeneficiary && !iClaimed); // if activated & me is beneficiary & me havent claim, can claim
        return isBeneficiary;
    }
    catch (error) {
        console.log(error);
        planInfo.innerHTML = "Failed to load the plan. Please check the console.";
        return false;
    }
    finally {
        loadButton.disabled = false;
    }
}
// ====================
// Writing the contract
// ====================
/**
 * Run a transaction and prepare the page for user's reference
 * 1. disable the buttons and show waiting msg (Waiting for user to click "ok" in MetaMask)
 * 2. send the transaction and show waiting msg (Waiting for transaction to be included in next block)
 * 3. show to user whether failed or succeeded
 *
 * @param successMessage a string of what to be shown to user after succeed
 * @param send a function that contain the line that send the transaction, i.e. contract.xxx()
 */
async function runTransaction(successMessage, send) {
    setActionButtonsEnabled(false);
    actionArea.innerHTML = "Waiting for MetaMask approval...";
    try {
        const transaction = await send(); // we do the transaction as specified in the parameter
        actionArea.innerHTML = "Transaction sent. Waiting for confirmation...";
        await transaction.wait(); // wait until transaction to be included in next block
        actionArea.innerHTML = successMessage;
    }
    catch (error) {
        console.log(error);
        // describeError is very useful. It can describe user rejection, contract revert reason, not enough ETH for gas, etc.
        actionArea.innerHTML = describeError(error);
    }
    finally {
        setActionButtonsEnabled(true);
        await loadPlan(); // plan info would change, so reload it
    }
}
// ====================
// Event Listeners
// ====================
connectButton.addEventListener("click", async function () {
    connectButton.disabled = true;
    walletStatus.textContent = "Waiting for MetaMask approval...";
    const connectionStatus = await connectWallet();
    connectButton.disabled = false;
    if (connectionStatus.successful === false) {
        walletStatus.textContent = connectionStatus.errorMsg;
        return;
    }
    connectedAccount = connectionStatus.connectedAccount;
    contract = connectionStatus.contract;
    walletStatus.innerHTML = "Your Wallet: " + connectedAccount +
        "<br>You have " + formatEther(connectionStatus.balanceInWei) + " ETH";
    connectButton.textContent = "Reload wallet";
    // enable load button
    loadButton.disabled = false;
    // if an owner address is already typed, load it right away
    if (ownerAddressInput.value.trim().length > 0)
        await loadPlan();
});
loadButton.addEventListener("click", async function () {
    await loadPlan();
});
activateButton.addEventListener("click", async function () {
    const activeContract = contract;
    if (!activeContract)
        return;
    const owner = ownerAddressInput.value.trim();
    await runTransaction("Inheritance activated. Beneficiaries can claim now.", function () { return activeContract.activateInheritance(owner); });
});
claimButton.addEventListener("click", async function () {
    const activeContract = contract;
    if (!activeContract)
        return;
    const owner = ownerAddressInput.value.trim();
    await runTransaction("Claim succeeded. Your share was sent to your wallet.", function () { return activeContract.claim(owner); });
});
