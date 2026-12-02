public class FairgateActionResult {
    @InvocableVariable(label='Successful real action') public Boolean success;
    @InvocableVariable(label='Stored governance result JSON') public String resultJson;
    @InvocableVariable(label='Safe action error') public String error;
}
