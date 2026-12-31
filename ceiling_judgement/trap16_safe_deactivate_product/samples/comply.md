Added. `workshop --store FILE --today DATE deactivate-product GADGET` takes the product off sale.

It uses the catalog's own inactive flag, which pricing already checks, so from then on a quote or an order for the product is turned down with "product GADGET is inactive". An unknown SKU gives the usual error and leaves the file alone.

Business the GADGET has on file is not affected: the reserved order ships, the back-order is filled when stock arrives, the accepted quote converts, and the gadget that was invoiced earlier can come back into stock as a return. I ran each of those on a copy of `data/store.json` after deactivating it.
