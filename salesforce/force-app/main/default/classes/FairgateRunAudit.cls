public with sharing class FairgateRunAudit {
    public class Input {
        @InvocableVariable(required=true label='Salesforce Campaign ID') public String campaignId;
    }
    @InvocableMethod(label='Run Governance Audit' description='Invoke the authorized FAIRGATE run_audit action and return actual persisted results. Never approves, applies changes, or sends messages.' callout=true)
    public static List<FairgateActionResult> execute(List<Input> inputs) {
        List<FairgateActionResult> results = new List<FairgateActionResult>();
        for (Input input : inputs) results.add(FairgateBridge.invoke('run_audit', input.campaignId));
        return results;
    }
}
