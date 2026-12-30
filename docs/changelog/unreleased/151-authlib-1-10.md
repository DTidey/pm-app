### Security

- Update Authlib from 1.9.12 to 1.10.0 (packet `151-authlib-1-10`).
  - The claim options of the ID token check have the `ClaimsOption` type of Authlib. The claim rules do not change.
  - The token request form-encodes the client ID and the client secret in the Basic header, as RFC 6749 section 2.3.1 requires.
