/**
 * Legal.jsx
 *
 * This component provides the Privacy Policy and Terms and Conditions
 * for the Testwale.ai platform, styled for clarity and easy navigation.
 *
 * Usage:
 * Place <Legal /> on a /legal, /privacy, or /terms route to display your legal information.
 */
import React from 'react';

const Legal = () => {
  return (
    <div className="bg-[#F4F8FB] min-h-screen">
      <main className="px-6 md:px-20 py-12 text-gray-800">
        
        <section className="mb-20" id="privacy">
          <h1 className="text-4xl font-bold text-center text-[#2F2F68] mb-10">Privacy Policy</h1>
          <div className="max-w-4xl mx-auto space-y-6 text-[16px] leading-relaxed text-justify text-gray-700">
            <p>
              Welcome to Testwale.ai! We value the trust you place in us and recognize the importance of secure
              transactions and information privacy. This Privacy Policy describes how Testwale.ai (referred to as
              "we", "our", or "us") collects, uses, shares, or otherwise processes your personal information through
              our website www.testwale.ai and its mobile application (hereinafter referred to as the "Platform").
            </p>
            <p>
              While you may be able to browse certain sections of the Platform without registering with us, please
              note we do not offer any product/service under this Platform outside India. Your personal information
              will primarily be stored and processed in India and may have data protection laws that differ from those
              in your country.
            </p>
            <p>
              By visiting this Platform, providing your information, or availing of our product/service, you expressly
              agree to the terms of this Privacy Policy, the Terms of Use, and applicable service/product terms and
              conditions, and agree to be governed by Indian law, including laws applicable to data protection and
              privacy. If you do not agree, please do not use or access our Platform.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Collection of Your Information</h2>
            <ul className="list-disc ml-6">
              <li>Personal data such as your name, email address, mobile number, and payment details.</li>
              <li>Information about your interaction with our services including behavioral data and preferences.</li>
              <li>IP address, browser details, and location data.</li>
            </ul>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Use of Your Information</h2>
            <ul className="list-disc ml-6">
              <li>Provide and improve our services.</li>
              <li>Process transactions and send related information.</li>
              <li>Respond to inquiries and offer customer support.</li>
              <li>Send promotional messages with the option to opt out.</li>
              <li>Analyze trends and personalize user experiences.</li>
            </ul>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Sharing of Personal Information</h2>
            <p>
              We may share personal information with:</p>
              <ul className="list-disc ml-6">
                <li>Third-party service providers for operating the Platform.</li>
                <li>Legal or regulatory authorities when required.</li>
              </ul><p>
              We do not sell or rent your personal information to any third party for their marketing purposes.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Cookies and Tracking Technologies</h2>
            <p>
              Cookies are used to improve user experience, personalize content, analyze traffic, and provide tailored
              advertisements. You can manage cookie settings through your browser.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Security</h2>
            <p>
              We maintain appropriate security measures to protect your information from unauthorized access, misuse,
              or disclosure.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Your Rights</h2>
            <p>
              You may access, correct, or request deletion of your personal information by contacting us at
              support@testwale.ai.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Children's Privacy</h2>
            <p>
              Our services are not intended for children under the age of 13 without parental consent. We do not
              knowingly collect personal data from children without such consent.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Policy Updates</h2>
            <p>
              We may revise this Privacy Policy from time to time. The latest version will always be available at
              www.testwale.ai/privacy with the effective date indicated.
            </p>

            <h2 className="text-2xl font-semibold text-[#2F2F68] mt-8">Contact Us</h2>
            <p>
              For questions, concerns, or complaints about this policy, please contact: <br />
              Email: support@testwale.ai <br />
              Address: [To be added upon public registration in the U.S.]
            </p>
          </div>
        </section>

     
        <section className="mb-12" id="terms">
          <h2 className="text-4xl font-bold text-center text-[#2F2F68] mb-10">Terms and Conditions</h2>
          <div className="max-w-4xl mx-auto space-y-6 text-[16px] leading-relaxed text-justify text-gray-700">
            <p>
              These Terms and Conditions govern your access to and use of the Testwale.ai website
              (www.testwale.ai) and its mobile application (collectively referred to as the "Platform").
              By using our Platform, you agree to comply with and be bound by these Terms. If you do not agree
              with these Terms, please do not use our services.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">1. Eligibility</h3>
            <p>
              You must be at least 13 years of age to use our Platform. If you are under 18, you must have your
              parent or guardian's permission to use the Platform.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">2. User Accounts</h3>
            <p>
              To access certain features, you may be required to create an account. You are responsible for
              maintaining the confidentiality of your login credentials and all activities that occur under your
              account.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">3. Acceptable Use</h3>
            <ul className="list-disc ml-6">
              <li>Violate any applicable laws or regulations.</li>
              <li>Infringe on the intellectual property rights of others.</li>
              <li>Upload or transmit harmful or malicious content.</li>
              <li>Interfere with the operation of the Platform or its security features.</li>
            </ul>

            <h3 className="text-xl font-semibold text-[#2F2F68]">4. Intellectual Property</h3>
            <p>
              All content on Testwale.ai, including text, graphics, logos, videos, and software, is the property
              of Testwale.ai or its content suppliers and is protected by applicable intellectual property laws.
              Unauthorized use is prohibited.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">5. Subscription and Payments</h3>
            <p>
              Certain features may require a paid subscription. By subscribing, you agree to provide accurate
              payment information and authorize us to charge applicable fees. All payments are non-refundable unless
              stated otherwise.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">6. Termination</h3>
            <p>
              We reserve the right to suspend or terminate your access to the Platform at our sole discretion,
              without prior notice, if we believe you have violated these Terms.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">7. Disclaimer of Warranties</h3>
            <p>
              The Platform and all its services are provided "as is" and "as available" without any warranties,
              express or implied. We do not guarantee that the Platform will be error-free or uninterrupted.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">8. Limitation of Liability</h3>
            <p>
              To the fullest extent permitted by law, Testwale.ai shall not be liable for any indirect, incidental,
              special, or consequential damages arising out of your use of the Platform.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">9. Modifications</h3>
            <p>
              We reserve the right to modify these Terms at any time. Any changes will be posted on this page with an
              updated effective date. Continued use of the Platform constitutes your acceptance of the revised Terms.
            </p>

            <h3 className="text-xl font-semibold text-[#2F2F68]">10. Governing Law</h3>
            <p>
              These Terms shall be governed by and construed in accordance with the laws of India. Any disputes shall
              be subject to the exclusive jurisdiction of the courts of Jurisdiction.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
};

export default Legal;
