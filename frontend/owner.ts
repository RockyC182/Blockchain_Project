// ====================
// Import and reference
// ====================

// import using node_modules
// "ethers" is a module helpful for our project dealing with Ethereum and smart contract
import {
    Contract,
    formatEther,
    isAddress,
    parseEther,
    parseUnits
} from "ethers";

// the object returned by "contract.xxx()". We need to import it because in runTransaction we need to describe a function which return this type
import type {
    ContractTransactionResponse
} from "ethers";

import {
    connectWallet,
    describeError,
    timePointToString,
    durationToString,
    toSeconds
} from "./shared.js";


// ====================
// Global Variables
// ====================

let connectedAccount: string | null = null;
let contract: Contract | null = null;

/** in Wei */
let accountBalance: bigint | null = null;


// ====================
// HTML Elements
// ====================
// remember: the selector needs "#" for an id. Without it, querySelector looks for a TAG called <actionArea>.

// wallet section
const walletStatus = document.querySelector<HTMLParagraphElement> ("#walletStatus")!;
const connectButton = document.querySelector<HTMLButtonElement> ("#connectButton")!;

// status section
const statusInfo = document.querySelector<HTMLDivElement> ("#statusInfo")!;
const reloadButton = document.querySelector<HTMLButtonElement> ("#reloadButton")!;

// action section: confirm
const confirmButton = document.querySelector<HTMLButtonElement> ("#confirmButton")!;

// action section: modify the plan
const actionArea = document.querySelector<HTMLDivElement> ("#actionArea")!;
const addDepositButton = document.querySelector<HTMLButtonElement> ("#addDepositButton")!;
const withdrawDepositButton = document.querySelector<HTMLButtonElement> ("#withdrawDepositButton")!;
const changeBeneficiaryButton = document.querySelector<HTMLButtonElement> ("#changeBeneficiaryButton")!;
const changeInactivityButton = document.querySelector<HTMLButtonElement> ("#changeInactivityButton")!;
const cancelButton = document.querySelector<HTMLButtonElement> ("#cancelButton")!;

function setActionButtonsEnabled(enabled: boolean): void {
    reloadButton.disabled = !enabled;
    confirmButton.disabled = !enabled;
    addDepositButton.disabled = !enabled;
    withdrawDepositButton.disabled = !enabled;
    changeBeneficiaryButton.disabled = !enabled;
    changeInactivityButton.disabled = !enabled;
    cancelButton.disabled = !enabled;
}


// ====================
// Reading the plan (view functions)
// ====================

// one beneficiary, in the shape we want to show on the page
interface BeneficiaryInfo {
    address: string;
    shareInPercent: number;   // 100% = 100.00
    claimed: boolean;
}

/**
 * Reads every beneficiary of a plan.
 *
 * getBeneficiary(owner, index) is a VIEW function, so each call returns the value directly (no .wait())
 * Hence We can use Promise.all to get every Beneficiary data at once. It saves time.
 */
async function getBeneficiaries(
    contract: Contract,
    owner: string,
    count: number
): Promise<BeneficiaryInfo[]> {
    
    // Promise means what store inside [] would be in at state of pending/fulfiled/rejected. 
    // <unknown> says to TS that after "fulfiled" state it will return sth of type unknown 
    // (so later we need type narrowing, or type assertion)
    const queries: Promise<unknown>[] = []; 
    for (let i = 0; i < count; i++) {
        queries.push(contract.getBeneficiary(owner, i));    // when this line is processed the request would be sent instantly
    }

    const results = await Promise.all(queries); // we wait until all request are fulfiled

    // function map() eat another function as its parameter. It then group all return value of that function into an array.
    // In that function: result is the parameter. map() would send results[0], [1], [2], ... into it.
    //                      what it return is BeneficiaryInfo
    return results.map(result => {  
        const row = result as [string, bigint, boolean];   // (wallet, sharePoint, claimed); We use "as" to assert that it must be sth
        return {
            address: row[0],
            shareInPercent: Number(row[1]) / 100,
            claimed: row[2],
        };
    });
}

/**
 * Reads the plan of the connected account and writes it into #statusInfo.
 * @returns true if the account HAS a plan (used to decide whether the buttons should be enabled)
 */
async function getStatus(): Promise<boolean> {
    if ( !contract || !connectedAccount) {
        statusInfo.innerHTML = "Please connect your wallet first.";
        return false;
    }
    try {
        const hasPlan = await contract.hasPlan(connectedAccount);
        if (!hasPlan) {
            statusInfo.innerHTML = "You do not have an inheritance plan yet.<br>" +
                "Please create one on the Getting Started page.";
            return false;
        }

        const contractInfo = await contract.getPlanSummary(connectedAccount);

        const balance             = contractInfo[0] as bigint;   // wei
        const lastCheckIn         = contractInfo[1] as bigint;   // timestamp
        const inactivityPeriod    = contractInfo[2] as bigint;   // seconds
        const deadline            = contractInfo[3] as bigint;   // timestamp
        const beneficiaryCount    = contractInfo[4] as bigint;
        const claimableBalance    = contractInfo[5] as bigint;   // wei
        const totalClaimed        = contractInfo[6] as bigint;   // wei
        const activated           = contractInfo[7] as boolean;

        const nowSeconds = Math.floor(Date.now() / 1000); // timestamp (actually, seconds since 1970 Jan 1)
        const secondsSinceCheckIn = nowSeconds - Number(lastCheckIn);  // the difference of two timestamps is a duration
        const deadlinePassed = (secondsSinceCheckIn >= inactivityPeriod);

        const beneficiaries = await getBeneficiaries(contract, connectedAccount, Number(beneficiaryCount));

        let innerHTML = `
            Your deposit: ${formatEther(balance)} ETH<br>
            Last check-in: ${timePointToString(Number(lastCheckIn))} (${durationToString(secondsSinceCheckIn)} ago)<br>
            Inactivity period: ${durationToString(Number(inactivityPeriod))}<br>
            Deadline: ${timePointToString(Number(deadline))}<br>
            Beneficiary count: ${Number(beneficiaryCount)}<br>
        `;

        for (let i = 0; i < beneficiaries.length; i++) {
            const beneficiary = beneficiaries[i];
            innerHTML += `beneficiary number ${i + 1}:<br>
                address: ${beneficiary.address}<br>
                share %: ${beneficiary.shareInPercent}<br>
            `;
            innerHTML += beneficiary.claimed
                ? `S/he has already claimed.<br><br>`   // if (beneficiary.claimed)
                : `S/he has not yet claimed.<br><br>`;  // else
        }


        if (activated && totalClaimed !== 0n) {
            innerHTML += `Status: activated — beneficiaries can claim now<br>
                They can claim: ${formatEther(claimableBalance)} ETH<br>
                They have claimed: ${formatEther(totalClaimed)} ETH<br>`;
        }
        else if (activated && totalClaimed === 0n) {
            innerHTML += `Status: activated — beneficiaries can claim now<br>
                Nobody has claimed yet, so you can still "Cancel your plan" to get the deposit back.<br>
                (Confirm / Withdraw / Change are disabled after activation.)<br>`;
        }
        else if (deadlinePassed) {
            innerHTML += `Status: the inactivity period is over, but nobody has activated the inheritance yet.<br>
                A beneficiary (or anyone) must call "Activate inheritance" first.<br>`;
        }
        else {
            const secondsLeft = Number(deadline) - nowSeconds;
            innerHTML += `Status: waiting<br>
            ${durationToString(secondsLeft)} left before anyone can activate it.<br>`;
        }

        statusInfo.innerHTML = innerHTML;
        return true;
    }
    catch (error) {
        console.log(error);
        statusInfo.innerHTML = "Failed to load your status. Please check the console.";
        return false;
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
async function runTransaction(
    successMessage: string, 
    send: () => Promise<ContractTransactionResponse>, // () before "=>" means this send() function has no parameter; thing after "=>" is what it returns
): Promise<void> {

    setActionButtonsEnabled(false);
    actionArea.innerHTML = "Waiting for MetaMask approval...";

    try {
        const transaction = await send(); // we do the transaction as specified in the parameter

        actionArea.innerHTML = "Transaction sent. Waiting for confirmation...";

        await transaction.wait();     // wait until transaction to be included in next block

        actionArea.innerHTML = successMessage;
    }
    catch (error) {
        console.log(error);
        // describeError is very useful. It can describe user rejection, contract revert reason, not enough ETH for gas, etc.
        actionArea.innerHTML = describeError(error); 
    }
    finally {
        // re-read the plan; if it no longer exists (e.g. after cancel), buttons stay disabled
        setActionButtonsEnabled(await getStatus());
    }
}


// ====================
// Forms shown inside #actionArea
// ====================

function showDepositForm(): void {
    actionArea.innerHTML = `
        <form id="depositForm">
            <label>
                Amount to deposit (ETH)
                <input id="depositAmount" type="text" placeholder="6.6767" required>
            </label>
            <button type="submit">Deposit</button>
        </form>
    `;

    // Adding event listener on the element we just create. When the element is removed (by clicking other buttons), 
    // the event listener of it would also be automatically recycled by the browser
    actionArea.querySelector<HTMLFormElement>("#depositForm")!.addEventListener("submit", async function (event) {
        event.preventDefault();

         // we are saving the contract into this constant, because:
         // ts would complain that contract may be null. 
         // type narrowing does not help because it would be used in an async function, 
         // ts would think that "hey after this time the value may be null again!"
        const activeContract = contract;
        if (!activeContract) return;

        const text = actionArea.querySelector<HTMLInputElement>("#depositAmount")!.value.trim();

        let amountInWei: bigint;
        try {
            // parseEther reads a string and return big int
            amountInWei = parseEther(text);
        }
        catch { // error means user type sth unexpected eg "6.67fah"
            actionArea.innerHTML = "Invalid amount. Please type something like 6.767";
            return;
        }

        if (amountInWei <= 0n) {    //bigint might also be negative/0 but we dun want
            actionArea.innerHTML = "Amount must be greater than 0";
            return;
        }

        await runTransaction("Deposit succeeded.", function () {
            // value: the amount to be deposited. When the function is payable we send it like this
            // gasLimit: for some reason MetaMask underestimate the gas limit (139,xxx vs the real 147,xxx) so we need to specify ourself
            return activeContract.deposit({ value: amountInWei, gasLimit: 200000n });
        });
    });
}

function showWithdrawForm(): void {
    actionArea.innerHTML = `
        <form id="withdrawForm">
            <label>
                Amount to withdraw (ETH)
                <input id="withdrawAmount" type="text" placeholder="0.0001" required>
            </label>
            <button type="submit">Withdraw</button>
        </form>
    `;

    actionArea.querySelector<HTMLFormElement>("#withdrawForm")!.addEventListener("submit", async function (event) {
        event.preventDefault();

        const activeContract = contract;
        if (!activeContract) return;

        const text = actionArea.querySelector<HTMLInputElement>("#withdrawAmount")!.value.trim();

        let amountInWei: bigint;
        try {
            amountInWei = parseEther(text);
        }
        catch {
            actionArea.innerHTML = "Invalid amount. Please type something like 6.676767";
            return;
        }

        if (amountInWei <= 0n) {
            actionArea.innerHTML = "Amount must be greater than 0.";
            return;
        }

        // remaining constrain amount withdraw <= amount deposit would be checked by the contract
        await runTransaction("Withdraw succeeded.", function () {
            return activeContract.withdraw(amountInWei);
        });
    });
}

type BeneficiaryParseResult =
    | { ok: true; addresses: string[]; shares: bigint[] }
    | { ok: false; message: string };

/**
 * Process text the user type:
 *     0x1111...,60
 *     0x2222...,40
 * into the two arrays the contract wants.
 */
function processBeneficiaryLines(text: string, owner: string): BeneficiaryParseResult {
    const lines = text.split("\n") // make "a\n b\nc \n \n" into ["a", " b", "c ", " ", ""]
        .map(line => line.trim())   // make ["a", " b", "c ", " ", ""] into ["a", "b", "c", "", ""]
        .filter(line => line.length > 0); // make ["a", "b", "c", "", ""] into ["a", "b", "c"]; filter inputs a function which determine what should be kept

    if (lines.length === 0)
        return { ok: false, message: "Please enter at least one beneficiary." };

    if (lines.length > 20)
        return { ok: false, message: "At most 20 beneficiaries are allowed." };

    const addresses: string[] = []; //although addresses is a const, the array inside can change
    const shares: bigint[] = [];
    let sum = 0n;

    for (const line of lines) {
        // 1. break line into parts
        const parts = line.split(",").map(part => part.trim());
        if (parts.length !== 2) // this mean user typed more than one ","
            return { ok: false, message: `Wrong format: "${line}". Use: address, share %` };

        const address = parts[0];
        const shareText = parts[1];

        // 2. Check address
        if (!isAddress(address))
            return { ok: false, message: `Not an Ethereum address: ${address}` };

        if (address.toLowerCase() === owner.toLowerCase())
            return { ok: false, message: "You cannot be your own beneficiary." };

        // .some: input a function and do this function for every element in the array. if at least one function return true, .some return true.
        if (addresses.some(otherAdress => otherAdress.toLowerCase() === address.toLowerCase()))
            return { ok: false, message: `Repeated beneficiary: ${address}` };

        // 3. check share
        let share: bigint; // in the form of share point (1% = 100 share point)
        try {
            share = parseUnits(shareText, 2);   // change shareText by moving decimal dot two place frontward
        }
        catch { // parseUnits return error if more than 2 decimal places
            return { ok: false, message: `Share can have at most 2 decimal places: ${shareText}` };
        }

        if (share < 1n || share > 10000n)
            return { ok: false, message: `Share must be between 0.01 and 100: ${shareText}` };

        // 4. all check pass, include them in array
        addresses.push(address);
        shares.push(share);
        sum += share;
    }

    if (sum !== 10000n)
        return { ok: false, message: `Shares must add up to exactly 100% (now ${Number(sum) / 100}%).` };

    return { ok: true, addresses, shares };
}

function showChangeBeneficiaryForm(): void {
    actionArea.innerHTML = `
        <form id="changeBeneficiaryForm">
            <label>
                One beneficiary per line, as: address, share %<br>
                <textarea id="beneficiaryLines" rows="4" cols="50" required
                    placeholder="0x1111...,60&#10;0x2222...,40"></textarea>
            </label>
            <button type="submit">Update beneficiaries</button>
        </form>
    `; // &#10 in placeholder means change line, ; is to seperate things (otherwise &#100 would mean other things)
    // rows and cols attribute is the size for the textarea

    actionArea.querySelector<HTMLFormElement>("#changeBeneficiaryForm")!.addEventListener("submit", async function (event) {
        event.preventDefault();

        const activeContract = contract;
        const owner = connectedAccount;
        if (!activeContract || !owner) return;

        const text = actionArea.querySelector<HTMLTextAreaElement>("#beneficiaryLines")!.value;
        const processed = processBeneficiaryLines(text, owner);

        if (!processed.ok) {
            actionArea.innerHTML = processed.message;
            return;
        }

        await runTransaction("Beneficiaries updated.", function () {
            return activeContract.updateBeneficiaries(processed.addresses, processed.shares);
        });
    });
}

function showChangeInactivityForm(): void {
    actionArea.innerHTML = `
        <form id="inactivityForm">
            <label>
                New inactivity period
                <input id="inactivityValue" type="number" min="1" value="180" required>
                <select id="inactivityUnit">
                    <option value="days">Days</option>
                    <option value="months">Months</option>
                    <option value="years">Years</option>
                </select>
            </label>
            <button type="submit">Update inactivity period</button>
        </form>
    `;

    actionArea.querySelector<HTMLFormElement>("#inactivityForm")!.addEventListener("submit", async function (event) {
        event.preventDefault();

        const activeContract = contract;
        if (!activeContract) return;

        let value:bigint;
        try {
            // in theory, user can type 1.3 days which could be converted into an integer of 
            // seconds and accepted by the contract. However, handling float is troublesome in
            // js. For example, 1.3 * 24 * 3600 would not return an integer (unlike what it should be in Math)
            // but sth like 112320.00000003, only because float is involved in the calculation. 
            // To simplify things, we only accept integer days/months/years.
            value = parseUnits(actionArea.querySelector<HTMLInputElement>("#inactivityValue")!.value, 0);
        }catch {
            actionArea.innerHTML = "Inactivity period must be a whole number of days/months/years.";
            return;
        }        

        const unit = actionArea.querySelector<HTMLSelectElement>("#inactivityUnit")!.value;
        const seconds = toSeconds(value, unit);

        if (seconds < 86400) {
            actionArea.innerHTML = "Inactivity period must be at least 1 day.";
            return;
        }
        if (seconds > 365 * 86400) {
            actionArea.innerHTML = "Inactivity period cannot exceed 365 days.";
            return;
        }

        await runTransaction("Inactivity period updated.", function () {
            return activeContract.updateInactivityPeriod(seconds);
        });
    });
}


// ====================
// Event Listeners
// ====================

connectButton.addEventListener("click", async function() {
    // disable the button to prevent multiple clicks when this function is still running
    connectButton.disabled = true;
    // show waiting msg
    walletStatus.textContent = "Waiting for MetaMask approval...";

    const connectionStatus = await connectWallet();

    connectButton.disabled = false;

    if (connectionStatus.successful === false) {
        walletStatus.textContent = connectionStatus.errorMsg;
        return;
    }

    connectedAccount = connectionStatus.connectedAccount;
    contract = connectionStatus.contract;
    accountBalance = connectionStatus.balanceInWei;

    walletStatus.innerHTML =  "Your Wallet: " + connectedAccount +  "<br>You have " + formatEther(accountBalance) + " ETH";
    connectButton.textContent = "Reload wallet";

    // only enable the action buttons if the account really has a plan
    setActionButtonsEnabled(await getStatus());
});

reloadButton.addEventListener("click", async function () {
    setActionButtonsEnabled(await getStatus());
});

confirmButton.addEventListener("click", async function () {
    const activeContract = contract;
    if (!activeContract) return;

    await runTransaction("Check-in confirmed. Your deadline has been pushed back.", function () {
        return activeContract.confirm();
    });
});

addDepositButton.addEventListener("click", showDepositForm);
withdrawDepositButton.addEventListener("click", showWithdrawForm);
changeBeneficiaryButton.addEventListener("click", showChangeBeneficiaryForm);
changeInactivityButton.addEventListener("click", showChangeInactivityForm);

cancelButton.addEventListener("click", async function () {
    const activeContract = contract;
    if (!activeContract) return;

    const sure = window.confirm(
        "This deletes your plan and refunds the deposit to you.\nAre you sure?"
    );
    if (!sure) return;

    await runTransaction("Plan cancelled. The deposit was refunded to you.", function () {
        return activeContract.cancelPlan();
    });
});
