public with sharing class FairgateGetRemediation {
    public class Input {
        @InvocableVariable(required=true label='Salesforce Campaign ID') public String campaignId;
    }
    @InvocableMethod(label='Get Remediation Recommendations' description='Invoke the authorized FAIRGATE get_remediation action and return actual persisted results. Never approves, applies changes, or sends messages.' callout=true)
    public static List<FairgateActionResult> execute(List<Input> inputs) {
        List<FairgateActionResult> results = new List<FairgateActionResult>();
        for (Input input : inputs) results.add(FairgateBridge.invoke('get_remediation', input.campaignId));
        return results;
    }
}
