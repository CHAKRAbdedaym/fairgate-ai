public with sharing class FairgateCheckEligibility {
    public class Input {
        @InvocableVariable(required=true label='Salesforce Campaign ID') public String campaignId;
    }
    @InvocableMethod(label='Check Approval Eligibility' description='Invoke the authorized FAIRGATE check_eligibility action and return actual persisted results. Never approves, applies changes, or sends messages.' callout=true)
    public static List<FairgateActionResult> execute(List<Input> inputs) {
        List<FairgateActionResult> results = new List<FairgateActionResult>();
        for (Input input : inputs) results.add(FairgateBridge.invoke('check_eligibility', input.campaignId));
        return results;
    }
}
