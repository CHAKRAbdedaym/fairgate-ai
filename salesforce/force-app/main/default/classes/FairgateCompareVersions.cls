public with sharing class FairgateCompareVersions {
    public class Input {
        @InvocableVariable(required=true label='Salesforce Campaign ID') public String campaignId;
    }
    @InvocableMethod(label='Compare Campaign Versions' description='Invoke the authorized FAIRGATE compare_versions action and return actual persisted results. Never approves, applies changes, or sends messages.' callout=true)
    public static List<FairgateActionResult> execute(List<Input> inputs) {
        List<FairgateActionResult> results = new List<FairgateActionResult>();
        for (Input input : inputs) results.add(FairgateBridge.invoke('compare_versions', input.campaignId));
        return results;
    }
}
