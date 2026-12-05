// ====================
// Import and reference
// ====================

// Reference is needed for typescript checker to know that "oh I need to check this out"
// It provides a description of what "window.ethereum"(MetaMask) is (eg its methods, properties)
// Otherwise the checker would be complain
// Q: why not use import?
// A: MetaMask is an extension. It may or may not appear in user's Chrome. We only know it in runtime, so we cannot use import.
/// <reference path="./metamask.d.ts" />

// import using node_modules
// "ethers" is a module helpful for our project dealing with Ethereum and smart contract
import {
    BrowserProvider,
    Contract,
    isCallException,
    isError
} from "ethers";

import type {
    InterfaceAbi
} from "ethers";

// a json file describing how the functions in the contract look like
import importedABI from "./InheritanceSystemABI.json" with {type: "json"};


// ====================
// Global Constants
// ====================

const SEPOLIA_CHAIN_ID: bigint = 11155111n; // the chain id is of type bigint, so we need "n" at the end
const CONTRACT_ADDRESS = "0xCeF8E371Ae6cDF0cc4C46f8Ac0117c15c071d97B";
const CONTRACT_ABI: InterfaceAbi = importedABI; // treat the abi as type "InterfaceAbi"



// ====================
// Wallet Connection
// ====================

export type ConnectionStatus = { 
    successful: true; 
    connectedAccount: string; // address
    contract: Contract;
    balanceInWei: bigint;
} | { 
    successful: false; 
    errorMsg: string;
}

// connect wallet button
// async function: need to wait for the user to approve or reject the connection request, and then return the result
export async function connectWallet(): Promise<ConnectionStatus> {
    /**
     * Function Outline:
     * 1) check whether MetaMask extension exist
     * 2) wrap the MetaMask extension in BrowserProvider for convenience
     * 3) request MetaMask for connection and get the accounts
     * 4) check whether the network is Sepolia
     * 5) get the address and amount of the first account
     * 6) request MetaMask for a signer 
     * 7) create a helper from class Contract to intereact with our smart contract more conveniently
     * 8) return the result
     * 9) catch the error from (2) to (8) and return the error message
     */
    // check if MetaMask is installed
    if (typeof window.ethereum === "undefined") {
        return {successful: false, errorMsg: "MetaMask is not installed."};
    }

    /**
     * We are wrapping our provider window.ethereum(MetaMask) into BrowserProvider and store it into provider.
     * Note that at this time, MetaMask hasnt agree to provide anything to us. We still need to connect with it in the next step.
     * 
     * Q: What is a provider?
     * A: A helper that send requests to other nodes in Ethereum network
     *      for example, to get the info on the smart contract, we just need to call the provider to do that for us
     * 
     * Q: What is a BrowserProvider?
     * A: A class provided by ethers.js, it has many methods which facilitate the interaction with the Ethereum network
     *      eg to get the current chain id: 
     *      if do not use BrowserProvider, we have to directly use window.ethereum as the provider:
     * 
     *      const chainId = await window.ethereum.request({method: "eth_chainId"});
     * 
     *      ie manually writing a json request to MetaMask, which is very troublesome and easy to make mistakes
     *      Hence, we use BrowserProvider to make it easier to use window.ethereum as the provider
     */
    const provider = new BrowserProvider(window.ethereum);

    try { // the following code may throw error. the provider MetaMask would throw error if sth unexpected happen, eg user decline request

        /**
         * request MetaMask for the account address using method "eth_requestAccounts"
         * (this is the default way to connect to MetaMask for a web page)
         * (at this time MetaMask would pop up a window and ask user to approve connection)
         * 
         * await: need to wait for the user to approve or reject the connection request, and then return the result
         * .send: a function of BrowserProvider, send the specified method (1st parameter) and the parameters of that method (2nd parameter) to the provider
         * (behind the screen, this send method will turn our parameters into a JSON-RPC request)
         * (JSON-RPC: a particular json format used to communicate between nodes, RPC = Remote Procedure Call)
         */ 
        const accounts: string[] = await provider.send("eth_requestAccounts", []);

        // ask for which network the provider is connecting now
        // (another way to say it: what group of nodes is the provider sending requests to?)
        const network = await provider.getNetwork();

        // check if the network is Sepolia
        if (network.chainId !== SEPOLIA_CHAIN_ID) {
            return {successful: false, errorMsg: "Please switch the network to Sepolia"};
        }

        // we use the first account selected by user in MetaMask (because user can actually select several accs)
        const connectedAccount = accounts[0]!;

        // get balance by requesting the provider(i.e. MetaMask)
        const balanceInWei = await provider.getBalance(connectedAccount);  
         
        /**
         * a signer is another helper that help us to deal with transaction sending in the blockchain
         * it does not hold the private key; the private key is in the hand of MetaMask
         * its only job is to communicate between the MetaMask and us
         * the signer is similar to provider, but signer mainly deal with write-operation, provider deal with read-operation
         */ 
        const signer = await provider.getSigner(); 

        /**
         * we create an object of class Contract. This does not create a contract, nor call any function on a contract.
         * class Contract help us to interact with the desired contract conveniently
         * for example, to call an external function in the contract, we write contract.createPlan();
         * 
         * we input signer as the third parameter, and the class itself will use the signer to get the job done
         * but in fact we can also use the provider as the parameter, then only view function can be used by the class
         */
        const contract = new Contract(CONTRACT_ADDRESS, CONTRACT_ABI, signer);

        return {successful:true, 
                connectedAccount: connectedAccount, 
                contract: contract, 
                balanceInWei: balanceInWei}
    }
    catch (error) { 
        return {successful: false, errorMsg: describeError(error)};
    }
}

// ====================
// Shared helpers
// ====================

/** Converts a timestamp to a formated string. */
export function timePointToString(timestamp: number): string {
    // A timestamp is actually the second passed since 1970-1-1,
    // the Date constructor takes milliseconds, so we need to multiply by 1000
    // toLocaleString() would turn the Date object into a string according to the location of the user, determining the local time zone and format 
    return new Date(timestamp * 1000).toLocaleString();
}

/** Convert a duration in seconds into formated string */
export function durationToString(totalSeconds: number): string {
    if (totalSeconds < 0) totalSeconds = 0;

    const days    = Math.floor(totalSeconds / 86400);
    const hours   = Math.floor((totalSeconds % 86400) / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = Math.floor(totalSeconds % 60);

    if (days > 0)  return `${days} days ${hours} hours ${minutes} minutes ${seconds} seconds`;
    if (hours > 0) return `${hours} hours ${minutes} minutes ${seconds} seconds`;
    if (minutes > 0) return `${minutes} minutes ${seconds} seconds`;
    return `${seconds} seconds`;
}

/** Turns any error thrown by ethers / MetaMask into one sentence a human can read. */
export function describeError(error: unknown): string {
    // isError is a function provided by ethers to check what type of error it is
    if (isError(error, "ACTION_REJECTED"))
        return "You rejected the request in MetaMask.";

    if (isError(error, "INSUFFICIENT_FUNDS"))
        return "Not enough ETH to pay for gas.";

    if (isError(error, "NETWORK_ERROR"))
        return "Cannot reach the network. Check your internet connection.";

    if (isError(error, "TIMEOUT"))
        return "The network request timed out. Please try again.";

    // isCallException return true if the error is about the contract reverting (failed the require)
    if (isCallException(error) && error.reason)
        return "The contract refused: " + error.reason;

    if (isCallException(error))
        return "The transaction failed on-chain (probably out of gas).";

    // check for MetaMask error codes, most of them are defined by EIP-1193 standard
    const code = (error as { info?: { error?: { code?: number } } })?. // it is type assertion. it tell TS checker that this error looks like this. and if it is not like this in the execution process, it just return undefined
                info?.error?.code;  // so after we assert the type, we can access the (potential) code property returned by MetaMask

    switch (code) {
        case 4001:  return "You rejected the request in MetaMask."; // just for defensive programming, because this case is already handled
        case 4100:  return "Please unlock MetaMask, or approve this site.";
        case 4900:  // similar as below; 4900 is no any chain can connect; 4901 is that specific chain cannot connect
        case 4901:  return "The wallet is disconnected. Please reconnect.";
        case 4902:  return "Sepolia is not added in MetaMask. Please add it first.";
    }

    if ((error as any)?.error?.code === -32002) // it is very strange that MetaMask put the "code" in two places. but we need to check it whatever
        return "A MetaMask request is already pending. Open the extension window.";

    // error is not handled by the above casess
    console.log(error);
    return "Unknown error. Please check the console.";
}

/**
 * change days, months, or years into seconds
 * @param value The inactivity period value (MUST BE INTEGER)
 * @param unit The unit of the inactivity period
 * @returns The inactivity period in seconds
 */
export function toSeconds(value: bigint, unit: string): bigint {

    // in theory, user can type 1.3 days which could be converted into an integer of 
    // seconds and accepted by the contract. However, handling float is troublesome in
    // js. For example, 1.3 * 24 * 3600 would not return an integer (unlike what it should be in Math)
    // but sth like 112320.00000003, only because float is involved in the calculation. 
    // To simplify things, we only accept integer days/months/years.

    const DAY = 24n * 60n * 60n;

    switch (unit) {
        case "days":   return value * DAY;
        case "months": return value * 30n * DAY;
        case "years":  return value * 365n * DAY;
        default:       return 0n;
    }
}
