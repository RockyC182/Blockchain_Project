/**
 * d.ts is the declaration file in Typescript. They are not needed in JS,
 * but they are needed for TS checker to know the types of the variables and functions in the code.
 */

// A provider is a helper that sends requests to other nodes in the Ethereum network.
// Eip1193Provider is the standard interface for Ethereum providers, implemented by MetaMask and other wallets.
import type {Eip1193Provider} from "ethers";

/**
 * we are telling the TS checker that window.ethereum is of type Eip1193Provider
 * otherwise it would complain, because window.ethereum is not a standard property of the Window interface.
 * (We have window.document, window.alert(), etc... these are standard properties of an "object" (note "w" and "W") of the Window interface.
 * But window.ethereum is not, because it is injected by MetaMask, a browser extension, at runtime)
 * 
 * declare global: when a ts/d.ts file has import/export statements, it is treated as a module
 *                  , and the types declared in it are not available globally.
 *                  To make the types available globally, we need to use declare global.
 * 
 * interface Window: we are extending the Window interface (instead of replacing it)
 * ?: it may exist, or it may not (user may not have MetaMask installed)
 */
declare global {
    interface Window {
        ethereum?: Eip1193Provider;
    }
}