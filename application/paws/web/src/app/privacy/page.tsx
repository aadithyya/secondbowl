import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
export default function Privacy() {
  return (<Page top={false}><BackBar title="Privacy" />
    <h1>How SecondBowl uses your information</h1>
    <p className="note">This is a plain-language draft that describes what the app does today. It has not been reviewed by a lawyer and must be before a public launch.</p>
    <h2>What we keep</h2>
    <ul className="stack"><li>Your username, a password stored only as a one-way hash, and an email address if you add one.</li><li>Your orders, what you bought, for which shelter, and the steps each order went through.</li><li>The shelters you save.</li><li>Shelters and kitchens: the details and documents you give us when you apply, and photos you upload.</li></ul>
    <h2>What we do not keep</h2><ul className="stack"><li>Card numbers. Payments will use an approved payment provider; today only a test payment exists.</li><li>Camera and location data inside photos. We remove it when a photo is uploaded.</li></ul>
    <h2>Who can see what</h2><ul className="stack"><li>A shelter’s exact address is never shown publicly. Only the kitchen that accepts an order, and our staff, can see it.</li><li>Shelter documents are visible to SecondBowl administrators only.</li><li>Photos a shelter shares in a feeding update are visible to the supporter who ordered, through short-lived links.</li><li>Our staff actions are written to an audit log.</li></ul>
    <h2>Your choices</h2><p>You can change your password and email in your profile. Deleting an account is not available in the app yet. Contact the SecondBowl team to ask.</p></Page>);
}
