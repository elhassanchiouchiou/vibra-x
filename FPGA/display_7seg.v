`timescale 1ns / 1ps

module display_7seg (
    input wire clk,
    input wire enable,

    input wire [15:0] rms_value,
    input wire [15:0] peak_value,

    output reg [6:0] seg,
    output reg [7:0] an,
    output wire dp
);

    reg [19:0] refresh_counter = 0;

    wire [2:0] digit_select;
    reg [3:0] digit;

    wire [15:0] rms_display;
    wire [15:0] peak_display;

    assign rms_display = (rms_value > 9999)
                       ? 16'd9999 : rms_value;

    assign peak_display = (peak_value > 9999)
                        ? 16'd9999 : peak_value;

    // Binary to decimal digits

    wire [3:0] r0, r1, r2, r3;
    wire [3:0] p0, p1, p2, p3;

    assign r0 = rms_display % 10;
    assign r1 = (rms_display / 10) % 10;
    assign r2 = (rms_display / 100) % 10;
    assign r3 = (rms_display / 1000) % 10;

    assign p0 = peak_display % 10;
    assign p1 = (peak_display / 10) % 10;
    assign p2 = (peak_display / 100) % 10;
    assign p3 = (peak_display / 1000) % 10;

    // Refresh counter

    always @(posedge clk) begin
        refresh_counter <= refresh_counter + 1;
    end

    assign digit_select = refresh_counter[19:17];

    // Decimal point OFF

    assign dp = 1'b1;

    // Multiplexing

    always @(*) begin

        an = 8'b11111111;
        digit = 0;

        if (enable) begin

            case (digit_select)

                3'd0: begin
                    an = 8'b11111110;
                    digit = p0;
                end

                3'd1: begin
                    an = 8'b11111101;
                    digit = p1;
                end

                3'd2: begin
                    an = 8'b11111011;
                    digit = p2;
                end

                3'd3: begin
                    an = 8'b11110111;
                    digit = p3;
                end

                3'd4: begin
                    an = 8'b11101111;
                    digit = r0;
                end

                3'd5: begin
                    an = 8'b11011111;
                    digit = r1;
                end

                3'd6: begin
                    an = 8'b10111111;
                    digit = r2;
                end

                3'd7: begin
                    an = 8'b01111111;
                    digit = r3;
                end

            endcase
        end
    end

    // Seven-segment decoder
    // seg[6:0] = {g,f,e,d,c,b,a}
    // Active LOW

    always @(*) begin

        case (digit)

            4'd0: seg = 7'b1000000;
            4'd1: seg = 7'b1111001;
            4'd2: seg = 7'b0100100;
            4'd3: seg = 7'b0110000;
            4'd4: seg = 7'b0011001;
            4'd5: seg = 7'b0010010;
            4'd6: seg = 7'b0000010;
            4'd7: seg = 7'b1111000;
            4'd8: seg = 7'b0000000;
            4'd9: seg = 7'b0010000;

            default: seg = 7'b1111111;

        endcase
    end

endmodule
