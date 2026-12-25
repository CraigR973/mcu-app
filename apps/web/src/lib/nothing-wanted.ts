/**
 * AS3 (MK61-06, UX62-03): what Deals and Wanted say while nothing is on Wanted. The eBay scan
 * then looks only for upgrades of films already owned (its films are "wanted or upgraded"), and
 * Wanted has been empty since 24 Nov. The sale-season push says the same words
 * (`NOTHING_WANTED` in the API's `services/ebay_watch/catalogue.py`). Whether to use Wanted
 * again is the owner's.
 */
export const NOTHING_WANTED = 'Nothing is on Wanted, so only upgrades are searched on eBay.'
