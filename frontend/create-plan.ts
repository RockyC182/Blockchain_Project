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

import { 
    connectWallet,
    describeError,
    toSeconds 
} from "./shared.js";


// ====================
// Global Constants
// ====================

const ESTIMATED_GAS_LIMIT: bigint = 1250000n; // maximum estimated amount of gas for executing .createPlan() and .deposit()
const ESTIMATED_GAS_PRICE: bigint = parseUnits("1.5", "gwei"); // in wei


// ====================
// Global Variables
// ====================

let connectedAccount: string | null = null;
let contract: Contract | null = null;

/** in Wei */ 
let accountBalance: bigint | null = null;

let beneficiaryCount = 1;


// ====================
// HTML Elements
// ====================
// for each elements that we would use later, we assign a const to it.

/**
 * document: the html
 * querySelector: search the first element that meet the criteria
 * HTMLxxxElement: we are sure that the type of the element is xxx (for typescript)
 * (so that the properties of that particular element can be used, eg value of input)
 * # means that we search by id
 * ! means that we are sure that the element exists (for typescript)
 * (so that the checker would not complain for it being null)
 */

// wallet section
const walletStatus = document.querySelector<HTMLParagraphElement> ("#walletStatus")!;
const connectWalletButton = document.querySelector<HTMLButtonElement> ("#connectWalletButton")!;

// beneficiary section
const beneficiaryList = document.querySelector<HTMLDivElement> ("#beneficiaryList")!;
const addBeneficiaryButton = document.querySelector<HTMLButtonElement> ("#addBeneficiaryButton")!;

// inactivity period section
const inactivityPeriodInput = document.querySelector<HTMLInputElement> ("#inactivityPeriodInput")!;
const inactivityPeriodUnit = document.querySelector<HTMLSelectElement> ("#inactivityUnit")!;

// deposit section
const depositInput = document.querySelector<HTMLInputElement> ("#depositInput")!;

// info buttons
const infoBeneficiaries = document.querySelector<HTMLButtonElement>("#infoBeneficiaries")!;
const infoInactivityPeriod = document.querySelector<HTMLButtonElement>("#infoInactivityPeriod")!;
const infoDeposit = document.querySelector<HTMLButtonElement>("#infoDeposit")!;

// the whole form
const inheritanceForm = document.querySelector<HTMLFormElement> ("#inheritanceForm")!;

// the info paragraph for user after creating the plan
const formStatus = document.querySelector<HTMLDivElement> ("#formStatus")!;


// ====================
// Helper Functions
// ====================

// type provide another name to the thing it represent
type BeneficiaryCheckResult = {
    ok: true;
    addresses: string[];
    shares: bigint[];
} | {
    ok: false;
    errorMsg: string;
}

/**
 * Validates the beneficiary input
 * check: 1) valid Ethereum address
 *      2) owner cannot be their own beneficiary
 *      3) no repeated beneficiary
 *      4) share % is of at most 2 decimal places
 *      5) share % is between 0.01 and 100
 *      6) total shares is exactly 100
 * 
 * @param ownerAccount The owner's Ethereum address
 * @returns ok and shares and addressses if valid, false and errro message otherwise
 */
function validateBeneficiaryInput(ownerAccount: string): BeneficiaryCheckResult {
    const addressElements = document.querySelectorAll<HTMLInputElement> ('[name="beneficiaryAddress"]');
    const shareElements = document.querySelectorAll<HTMLInputElement> ('[name="beneficiaryShare"]');

    const addresses = Array.from(addressElements, input => input.value.trim());
    const shares    = Array.from(shareElements,   input => input.value); 

    // check address is valid, not the owner, and not repeated
    for (const address of addresses) {
        if (!isAddress(address)) {
            return { ok: false, errorMsg: `Invalid beneficiary address: ${address}` };
        }
        // the address might be in all big letter, all small letter, or a mix of both (which contain checksum)
        // isAddress would only give false for address containing a mix of both big and small letter, but not matching the checksum
        // so we need to convert both to lower case for comparison
        if (address.toLowerCase() === ownerAccount.toLowerCase()) {
            return { ok: false, errorMsg: "The owner cannot be their own beneficiary." };
        }
        if (addresses.filter(otherAdress => otherAdress.toLowerCase() === address.toLowerCase()).length > 1) {
            return { ok: false, errorMsg: "No repeated beneficiary is allowed." };
        }
    }

    // check share is valid and total shares is 100
    let totalShares = 0n;
    const sharesInPoints: bigint[] = [];
    for (const shareStr of shares) {
        let share: bigint = 0n;
        try {
            share = parseUnits(shareStr, 2); 
        } catch {
            return { ok: false, errorMsg: "Each share can have at most 2 decimal places, like 67.67%" };
        }

        if (share < 1n || share > 10000n) {
            return { ok: false, errorMsg: "Each share must be between 0.01% and 100%." };
        }
        totalShares += share;
        sharesInPoints.push(share);
    }
    if (totalShares !== 10000n) {
        return { ok: false, errorMsg: "The total shares must equal 100%." };
    }
    return { ok: true, addresses: addresses, shares: sharesInPoints };
}

type PeriodCheckResult = {
    ok: true;
    periodInSeconds: bigint;
} | {
    ok: false;
    errorMsg: string;
}

/**
 * Checks if the inactivity period is valid (an integer, in range specified by constants).
 * @param value The inactivity period input string
 * @param unit The unit of the inactivity period
 * @returns True and the period in seconds if valid, false and error message otherwise
 */
function validateInactivityPeriod(valueStr: string, unit: string): PeriodCheckResult {
    let value: bigint;
    try {
        value = parseUnits(valueStr, 0); // check if value is an integer
    } 
    catch {
        return { ok: false, errorMsg: "Inactivity period must be an integer." };
    }
    value = toSeconds(value, unit); // convert to seconds

    if (value < 86400n) { // 1 day
        return { ok: false, errorMsg: "Inactivity period must be at least 1 day." };
    } 
    if (value > 86400n * 365n) { // 1 year
        return { ok: false, errorMsg: "Inactivity period cannot exceed 1 year." };
    }
    return { ok: true , periodInSeconds: value };
}

type DepositCheckResult = {
    ok: true;
    depositInWei: bigint;
} | {
    ok: false;
    errorMsg: string;
}

/**
 * Validates the deposit input 
 * 
 * 1) can be converted into integer wei
 * 
 * 2) not negative or zero
 * 
 * 3) user can pay for deposit and gas fee
 * this is important because creating a plan actually need 2 transactions. 
 * MetaMask would not know that, so it would not warn user that they do not have enough balance for the second transaction.
 *
 * @param valueStr The deposit amount string
 * @returns true and the deposit amount in wei if valid, false and error message if invalid
 */
function validateDepositInput(valueStr: string): DepositCheckResult {
    let depositInWei: bigint;
    try {
        depositInWei = parseEther(valueStr);
    } 
    catch { // even if converted to wei, it still have decimal place (so the user input sth that converted into wei is not an integer)
        return { ok: false, errorMsg: "Please enter a valid deposit amount that can be expressed in integer wei" };
    }
    if (depositInWei < 1n) {
        return { ok: false, errorMsg: "Enter a deposit of at least 1 wei" };
    }

    // below: check if user can pay for deposit and gas fee
    if (accountBalance === null) return { ok: false, errorMsg: "Account balance is not available" };

    if (accountBalance < depositInWei) {
        return { ok: false, errorMsg: "You do not have enough amount for deposit" };
    }

    const gasFeeInWei = ESTIMATED_GAS_PRICE * ESTIMATED_GAS_LIMIT; 

    if (accountBalance < depositInWei + gasFeeInWei) {
        return { ok: false, errorMsg: `You do not have enough amount for deposit and gas fee <br>
            deposit: ${formatEther(depositInWei)} <br>
            gas fee: ${formatEther(gasFeeInWei)} <br>
            total payable: ${formatEther(depositInWei + gasFeeInWei)} <br>
            Your account balance: ${formatEther(accountBalance)}`};
    }

    return { ok: true, depositInWei: depositInWei };
}

function showInfo(message: string): void {
    alert(message);
}


// ====================
// Event Listeners
// ====================
/**
 * Event listeners are used to handle user interactions with the web page.
 * first input is the event type (type of interaction): click, change, submit, etc
 * second input are the function to be called when the event happens
 * and it is declared right here as an anonymous function (without a name)
 */

// To add more beneficiary input rows
addBeneficiaryButton.addEventListener("click", function () {
    // check button numbers havent reach maximum
    if (beneficiaryCount >= 20) {
        formStatus.innerHTML = "At most 20 beneficiaries!";
        return;
    }

    // Create a new <div> element in memory.
    // It has not been inserted into the HTML page yet.    
    const newRow = document.createElement("div");

    // give the newRow a class
    newRow.className = "beneficiaryRow";

    // adding innerHTML into the div
    // using "`", because this can be used for strings with multiple lines
    // new elements added: 1) label and input for address, 2) label and input for share %, 3) remove button
    newRow.innerHTML = `
        <label>
            Address
            <input
                name="beneficiaryAddress"
                type="text"
                placeholder="0x..."
                required
            >
        </label>

        <label>
            Share %
            <input
                name="beneficiaryShare"
                type="number"
                min="0.01"
                max="100"
                placeholder="67.67"
                step="0.01"
                required
            >
        </label>

        <button
            type="button"
            class="removeBeneficiaryButton"
        >
            Remove
        </button>
    `;

    // add the new row into the page by specifying that the whole code should be put under beneficiaryList
    beneficiaryList.appendChild(newRow);

    beneficiaryCount++;
});

// to remove a beneficiary input row
beneficiaryList.addEventListener("click", function (event) {
    const clickedElement = event.target; // event.target refers to the deepest element that the event happened on (but not beneficiaryList itself)

    /**
     * typescirpt checker might complain that event.target might be null
     * Q: why could it be null?
     * A: we are declaring a function here. For the checker, it is possible that the function is called with a null value of event.target
     *      (although it is impossible because the function is only called when event happens)
     *
     * instanceof: an operator to check if an object is an instance of a class (or a subclass)
     */ 
    if (!(clickedElement instanceof HTMLElement)) // ensure that the clicked element is an HTML element (this is called type narrowing in typescript)
        return;

    /**
     * Ensure that the one clicked is remove button.
     *
     * We use class to identify the element because the id is supposed to be unique, 
     * and name are usually used for form elements like input and select
     * 
     * We are not directly using className to compare here because there could be multiple classes in a element in HTML
     * (in this case, this is fine, but it is a good practice not to do this)
     * 
     * classList: a property of HTMLElement that contains the list of classes of the element.
     * eg in HTML: <div class="class1 class2 class3">, the classList would be ["class1", "class2", "class3"].
     *
     * contains: a method of classList that checks if the element has a certain class.
     */
    if (!clickedElement.classList.contains("removeBeneficiaryButton"))
        return;

    // find the parent of the button clicked, ie the whole row, and then remove it
    // closest: a method of HTMLElement that finds the closest ancestor of the element that matches the selector.
    // (it checks for itself, its parent, grandparent, etc, but not the "siblings")
    const row = clickedElement.closest(".beneficiaryRow");

    // row would not be null, but we still check it to avoid typescript checker complaining
    if (row === null) 
        return;

    row.remove();
    beneficiaryCount--;
});

/**
 * Event listeners for wallet button, submit button and info buttons
 * 
 * Originally, these are done in HTML using onclick (automatically added event listener)
 * When changing to typescript, modules are imported.
 * A js file must also be identified as a module for the browser in order to import other modules
 * Hence in html we need to specify type="module" (instead of a classic script) for the js file made from this ts file
 * However, the js functions are not in the global scope anymore when js file is identified as a module
 * We could let window.functionName = functionName to make it global,
 * but using event listener is a better practice
 * */ 

connectWalletButton.addEventListener("click", async function() {
    // disable the button to prevent multiple clicks when this function is still running
    connectWalletButton.disabled = true;
    // show waiting msg
    walletStatus.textContent = "Waiting for MetaMask approval...";
    
    const connectionStatus = await connectWallet();

    connectWalletButton.disabled = false;
    
    if (connectionStatus.successful === false) {
        walletStatus.textContent = connectionStatus.errorMsg;
        return;
    }
                
    connectedAccount = connectionStatus.connectedAccount;
    contract = connectionStatus.contract;
    accountBalance = connectionStatus.balanceInWei;

    walletStatus.innerHTML =  "Your Wallet: " + connectedAccount +  "<br>You have " + formatEther(accountBalance) + " ETH";
    connectWalletButton.textContent = "Reload wallet";
});

// the element of the listener is the form. 
// The submit event is triggered when the submit button is clicked/ enter is pressed in inputting the last field
inheritanceForm.addEventListener("submit", createInheritancePlan); 

infoBeneficiaries.addEventListener("click", function() {
    showInfo("Enter the wallet address and share percentage for each beneficiary." + 
        "\nShare percentage is up to two decimal places." +
        "\nAt most 20 beneficiaries can be included.");
})

infoInactivityPeriod.addEventListener("click", function() {
    showInfo("The inheritance becomes claimable if the owner does not check in before this period expires.");
})

infoDeposit.addEventListener("click", function() {
    showInfo("This is the amount of Ether deposited into the inheritance contract.");
})


// ====================
// Form Submission
// ====================

async function createInheritancePlan(event: SubmitEvent): Promise<void> {
    /**
     * Function Outline:
     * 1) preparation: prevent refreshing, disable button
     * 2) check if wallet is properly connected and user already has plan
     * 3) validate inputs
     * 4) request MetaMask for the two transactions
     * 5) catch errors
     */

    // Prevent the form from refreshing the page.
    // because the default behavior of a form submission is to refresh the page
    event.preventDefault();

    // check ownerAcc / contract exist
    // !xxx return true when xxx is null/undefined/empty string
    if (!connectedAccount || !contract) {
        formStatus.innerHTML = "Connect MetaMask first.";
        return;
    }

    if (!(event.submitter instanceof HTMLButtonElement))  return; // type narrowing
    event.submitter.disabled = true; // disable the submit button

    try {
        const hasPlan = await contract.hasPlan(connectedAccount);
        if (hasPlan) {
            formStatus.innerHTML = `You already have an inheritance plan!<br>
                Please go to <a href="owner.html">Owner page</a> to check your account status on the contract`;
            event.submitter.disabled = false;
            return;
        }
    } catch (error) { // if contract call fails
        formStatus.innerHTML = describeError(error);
        event.submitter.disabled = false;
        return;
    }

    // get and validate beneficiary inputs
    const beneficiaryCheckResult = validateBeneficiaryInput(connectedAccount);

    // get and validate inactivity period
    const periodCheckResult = validateInactivityPeriod(inactivityPeriodInput.value, inactivityPeriodUnit.value);

    // validate deposit
    const depositCheckResult = validateDepositInput(depositInput.value);
    
    if (!periodCheckResult.ok || !beneficiaryCheckResult.ok || !depositCheckResult.ok) {
        let errorMsg = "";
        if (!periodCheckResult.ok) {
            errorMsg += periodCheckResult.errorMsg + "<br>";
        }
        if (!beneficiaryCheckResult.ok) {
            errorMsg += beneficiaryCheckResult.errorMsg + "<br>";
        }
        if (!depositCheckResult.ok) {
            errorMsg += depositCheckResult.errorMsg + "<br>";
        }
        formStatus.innerHTML = errorMsg;
        event.submitter.disabled = false;
        return;
    }

    event.submitter.textContent = "loading..."

    try {
        // Ask MetaMask to broadcast the transaction, and wait for it to be included in a block.
        const transaction1 = await contract.createPlan(
            beneficiaryCheckResult.addresses,
            beneficiaryCheckResult.shares,
            periodCheckResult.periodInSeconds);
        formStatus.innerHTML = "Transaction broadcasted. Waiting for confirmation.";     
        await transaction1.wait();
        // first transaction done.
        formStatus.innerHTML = "Plan created. Please confirm the deposit transaction"

        // do the same for the second transaction
        // deposit() is payable, but no parameter needed. we need to send the value as a json format
        // gasLimit: it has been tested that for some reason, the default gas limit set by MetaMask is only 139,031 
        //              which is not enough (actual is 147,xxx). We need to set it manually.
        const transaction2 = await contract.deposit({value: depositCheckResult.depositInWei,  gasLimit: 200000n,}) 
        formStatus.innerHTML = "Transaction broadcasted. Waiting for confirmation.";     
        await transaction2.wait();
        formStatus.innerHTML = `Inheritance plan created successfully. <br>
            Please go to <a href="owner.html">Owner page</a> to check your account status on the contract`;    
    } 
    catch (error) {
        console.error(error);
        formStatus.innerHTML = describeError(error);
    } 
    finally {
        event.submitter.disabled = false;
        event.submitter.textContent = "Create Inheritance Plan";
    }
}